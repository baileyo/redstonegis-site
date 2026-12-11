<?php
// Critter Log accounts: sign in, set or reset a password, see signed-in phones,
// and (admins) add people and turn accounts on or off.
declare(strict_types=1);
require __DIR__ . '/api/lib.php';

session_name('critterlog');
session_set_cookie_params([
    'lifetime' => 0,
    'path' => '/',
    'secure' => !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off',
    'httponly' => true,
    'samesite' => 'Lax',
]);
session_start();
header('X-Frame-Options: DENY');
header('Referrer-Policy: no-referrer'); // keeps ?set= tokens out of Referer headers

$pdo = db();
if (empty($_SESSION['csrf'])) $_SESSION['csrf'] = bin2hex(random_bytes(16));

function go(string $msg = '', string $to = 'account.php'): void {
    if ($msg !== '') $_SESSION['flash'] = $msg;
    header('Location: ' . $to);
    exit;
}

/** The signed-in web user, re-read every request so a turned-off account is signed out at once. */
function web_user(): ?array {
    if (empty($_SESSION['uid'])) return null;
    $u = find_user($_SESSION['uid']);
    if (!$u || !(int) $u['active']) { unset($_SESSION['uid']); return null; }
    return $u;
}

function valid_link(string $token): ?array {
    if (!preg_match('/^[0-9a-f]{48}$/', $token)) return null;
    $q = db()->prepare('SELECT * FROM password_links WHERE token_hash = ? AND used_at IS NULL AND expires_at > ?');
    $q->execute([hash('sha256', $token), now_ms()]);
    return $q->fetch() ?: null;
}

$me = web_user();
$setToken = (string) ($_GET['set'] ?? $_POST['set'] ?? '');
$error = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!hash_equals($_SESSION['csrf'], (string) ($_POST['csrf'] ?? ''))) go('That form expired. Please try again.');
    $do = (string) ($_POST['do'] ?? '');

    if ($do === 'login') {
        [$u, $err] = check_password((string) ($_POST['email'] ?? ''), (string) ($_POST['password'] ?? ''));
        if (!$u) { usleep(400000); $error = $err; }
        else { session_regenerate_id(true); $_SESSION['uid'] = $u['user_id']; go(); }
    }

    if ($do === 'request_link') {
        $email = (string) ($_POST['email'] ?? '');
        $u = user_for_email($email);
        if ($u && (int) $u['active']) {
            $recent = $pdo->prepare('SELECT COUNT(*) FROM password_links WHERE user_id = ? AND expires_at > ?');
            $recent->execute([$u['user_id'], now_ms() + 50 * 60 * 1000]); // links made in the last 10 minutes
            if ((int) $recent->fetchColumn() < 3) {
                send_password_link($u, 'Someone (hopefully you) asked to set the password for your Critter Log account, ' . $u['email'] . '.');
            }
        }
        go('If ' . trim($email) . ' has a Critter Log account, a link to set the password is on its way. Check your email (and spam).');
    }

    if ($do === 'set_password') {
        $link = valid_link($setToken);
        $p1 = (string) ($_POST['password'] ?? '');
        if (!$link) go('That link has expired or was already used. Ask for a new one below.');
        if (mb_strlen($p1) < 10) $error = 'Use at least 10 characters.';
        elseif ($p1 !== (string) ($_POST['password2'] ?? '')) $error = 'The two passwords do not match.';
        else {
            $pdo->prepare('UPDATE password_links SET used_at = ? WHERE token_hash = ?')->execute([now_ms(), $link['token_hash']]);
            $pdo->prepare('UPDATE users SET password_hash = ?, failed_logins = 0, locked_until = NULL WHERE user_id = ?')
                ->execute([password_hash($p1, PASSWORD_DEFAULT), $link['user_id']]);
            session_regenerate_id(true);
            $_SESSION['uid'] = $link['user_id'];
            go('Password saved. Use the same email and password to sign in on the Critter Log app.');
        }
    }

    if ($do === 'logout') { $_SESSION = []; session_destroy(); session_start(); $_SESSION['csrf'] = bin2hex(random_bytes(16)); go('Signed out.'); }

    if ($me && $do === 'revoke_phone') {
        $h = (string) ($_POST['token'] ?? '');
        $admin = $me['role'] === 'admin';
        $q = $pdo->prepare('UPDATE app_tokens SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL'
            . ($admin ? '' : ' AND user_id = ?'));
        $q->execute($admin ? [now_ms(), $h] : [now_ms(), $h, $me['user_id']]);
        go('That phone is signed out. It will ask to sign in again before its next upload.');
    }

    if ($me && $me['role'] === 'admin') {
        if ($do === 'add_user') {
            $email = strtolower(trim((string) ($_POST['email'] ?? '')));
            $role = ($_POST['role'] ?? '') === 'admin' ? 'admin' : 'observer';
            if (!filter_var($email, FILTER_VALIDATE_EMAIL)) go('That email address does not look right.');
            if (find_user_by_email($email)) go("$email already has an account.");
            $u = create_user($email, $role, trim((string) ($_POST['name'] ?? '')) ?: null);
            $sent = send_password_link($u, $me['email'] . ' added you to Critter Log, the voice app for logging wildlife '
                . 'and roadkill from the road. Set a password, then sign in on the app with ' . $email . '.');
            go("Added $email." . ($sent ? ' They have an email with a link to set their password (it works for 1 hour; they can ask for a new one on this page).' : ' The email could not be sent.'));
        }
        $target = find_user((string) ($_POST['user'] ?? ''));
        if ($target && $target['user_id'] !== $me['user_id']) {
            if ($do === 'toggle_active') {
                $on = (int) $target['active'] ? 0 : 1;
                $pdo->prepare('UPDATE users SET active = ? WHERE user_id = ?')->execute([$on, $target['user_id']]);
                if (!$on) $pdo->prepare('UPDATE app_tokens SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL')
                    ->execute([now_ms(), $target['user_id']]);
                go($target['email'] . ($on ? ' can sign in again.' : ' is turned off and signed out of every phone.'));
            }
            if ($do === 'toggle_admin') {
                $role = $target['role'] === 'admin' ? 'observer' : 'admin';
                $pdo->prepare('UPDATE users SET role = ? WHERE user_id = ?')->execute([$role, $target['user_id']]);
                go($target['email'] . " is now $role.");
            }
        }
    }
    if (!$error) go();
}

$flash = $_SESSION['flash'] ?? '';
unset($_SESSION['flash']);
$csrf = h($_SESSION['csrf']);
$link = $setToken !== '' ? valid_link($setToken) : null;
$linkUser = $link ? find_user($link['user_id']) : null;

$fmt = fn($ms) => $ms ? local_time((int) $ms) : 'never';
$phones = [];
$users = [];
if ($me) {
    $admin = $me['role'] === 'admin';
    $q = $pdo->query('SELECT t.token_hash, t.device_name, t.created_at, t.last_used_at, u.email FROM app_tokens t
        JOIN users u ON u.user_id = t.user_id WHERE t.revoked_at IS NULL'
        . ($admin ? '' : ' AND t.user_id = ' . $pdo->quote($me['user_id'])) . ' ORDER BY t.created_at DESC');
    $phones = $q->fetchAll();
    if ($admin) {
        $users = $pdo->query('SELECT u.*, (SELECT COUNT(*) FROM observations o WHERE o.observer_email = u.email) AS n_obs
            FROM users u ORDER BY u.created_at')->fetchAll();
    }
}
?><!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Account | Critter Log</title>
<link rel="icon" type="image/svg+xml" href="assets/critterlog-mark.svg">
<meta name="theme-color" content="#141414">
<meta name="robots" content="noindex">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Overpass:wght@400;600;700;800;900&display=swap">
<link rel="stylesheet" href="assets/brand.css">
<style>
  main { max-width: 760px; margin: 0 auto; padding: 16px; }
  .card { background: #fff; border-radius: 12px; padding: 16px 18px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(30,43,36,.12); }
  .card h2 { font-family: var(--display); font-weight: 900; font-size: 20px; margin: 0 0 10px; }
  label { font-size: 13px; font-weight: 600; display: block; margin-bottom: 10px; }
  input, select { margin-top: 3px; font-size: 16px; }
  .cl-btn { font-size: 16px; padding: 11px 18px; }
  .msg { background: #D5ECF0; padding: 10px 14px; border-radius: 10px; margin-bottom: 14px; }
  .err { background: #F6D9CF; color: #7A2A10; padding: 10px 14px; border-radius: 10px; margin-bottom: 14px; }
  .muted { color: var(--muted); font-size: 13px; line-height: 1.5; }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  td, th { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--line); vertical-align: top; }
  th { font-size: 12px; text-transform: uppercase; color: var(--muted); }
  td form { display: inline; }
  .small { font-size: 13px; padding: 6px 10px; }
  .row { display: grid; grid-template-columns: 2fr 1.4fr 1fr; gap: 10px; align-items: end; }
  .pill { font-size: 11px; font-weight: 700; text-transform: uppercase; padding: 2px 7px; border-radius: 4px; background: var(--accent); }
  .off { background: #E6E6E0; color: var(--muted); }
  @media (max-width: 600px) { .row { grid-template-columns: 1fr; } .hide-sm { display: none; } }
</style>
</head>
<body>
<header class="cl-header">
  <img src="assets/critterlog-mark.svg" alt="">
  <a class="cl-word" href="./">Critter <span>Log</span></a>
  <p>Account</p>
</header>
<main>
<?php if ($flash): ?><div class="msg"><?= h($flash) ?></div><?php endif; ?>
<?php if ($error): ?><div class="err"><?= h($error) ?></div><?php endif; ?>

<?php if ($setToken !== ''): ?>
  <?php if ($linkUser): ?>
  <div class="card">
    <h2>Set your password</h2>
    <p class="muted">For <b><?= h($linkUser['email']) ?></b>. You will use this email and password to sign in on the Critter Log app.</p>
    <form method="post" action="account.php">
      <input type="hidden" name="csrf" value="<?= $csrf ?>"><input type="hidden" name="do" value="set_password">
      <input type="hidden" name="set" value="<?= h($setToken) ?>">
      <label>New password (at least 10 characters)<input type="password" name="password" autocomplete="new-password" minlength="10" required></label>
      <label>Same password again<input type="password" name="password2" autocomplete="new-password" minlength="10" required></label>
      <button class="cl-btn">Save password</button>
    </form>
  </div>
  <?php else: ?>
  <div class="err">That link has expired or was already used. Ask for a new one below.</div>
  <?php endif; ?>
<?php endif; ?>

<?php if ($me): ?>
  <div class="card">
    <h2>Signed in</h2>
    <p><b><?= h($me['email']) ?></b> <span class="pill"><?= h($me['role']) ?></span></p>
    <form method="post" action="account.php"><input type="hidden" name="csrf" value="<?= $csrf ?>">
      <input type="hidden" name="do" value="logout"><button class="cl-btn cl-btn-dark small">Sign out of this page</button></form>
  </div>

  <div class="card">
    <h2><?= $me['role'] === 'admin' ? 'Signed-in phones (everyone)' : 'Your signed-in phones' ?></h2>
    <?php if (!$phones): ?><p class="muted">No phones are signed in.</p><?php else: ?>
    <table>
      <tr><th>Phone</th><?php if ($me['role'] === 'admin'): ?><th>Account</th><?php endif; ?><th class="hide-sm">Signed in</th><th>Last upload</th><th></th></tr>
      <?php foreach ($phones as $p): ?>
      <tr><td><?= h($p['device_name']) ?></td>
        <?php if ($me['role'] === 'admin'): ?><td><?= h($p['email']) ?></td><?php endif; ?>
        <td class="hide-sm"><?= h($fmt($p['created_at'])) ?></td><td><?= h($fmt($p['last_used_at'])) ?></td>
        <td><form method="post" action="account.php"><input type="hidden" name="csrf" value="<?= $csrf ?>">
          <input type="hidden" name="do" value="revoke_phone"><input type="hidden" name="token" value="<?= h($p['token_hash']) ?>">
          <button class="cl-btn cl-btn-dark small">Sign out</button></form></td></tr>
      <?php endforeach; ?>
    </table>
    <?php endif; ?>
    <p class="muted">Lost a phone? Sign it out here and it can no longer upload.</p>
  </div>

  <?php if ($me['role'] === 'admin'): ?>
  <div class="card">
    <h2>People who can submit</h2>
    <table>
      <tr><th>Email</th><th>Role</th><th class="hide-sm">Records</th><th class="hide-sm">Last sign-in</th><th></th></tr>
      <?php foreach ($users as $u): $self = $u['user_id'] === $me['user_id']; ?>
      <tr><td><?= h($u['email']) ?><?= $u['password_hash'] ? '' : '<br><span class="muted">no password yet</span>' ?></td>
        <td><span class="pill <?= (int) $u['active'] ? '' : 'off' ?>"><?= (int) $u['active'] ? h($u['role']) : 'off' ?></span></td>
        <td class="hide-sm"><?= (int) $u['n_obs'] ?></td><td class="hide-sm"><?= h($fmt($u['last_login_at'])) ?></td>
        <td><?php if (!$self): ?>
          <form method="post" action="account.php"><input type="hidden" name="csrf" value="<?= $csrf ?>">
            <input type="hidden" name="user" value="<?= h($u['user_id']) ?>"><input type="hidden" name="do" value="toggle_active">
            <button class="cl-btn cl-btn-dark small"><?= (int) $u['active'] ? 'Turn off' : 'Turn on' ?></button></form>
          <form method="post" action="account.php"><input type="hidden" name="csrf" value="<?= $csrf ?>">
            <input type="hidden" name="user" value="<?= h($u['user_id']) ?>"><input type="hidden" name="do" value="toggle_admin">
            <button class="cl-btn cl-btn-dark small"><?= $u['role'] === 'admin' ? 'Make observer' : 'Make admin' ?></button></form>
        <?php else: ?><span class="muted">you</span><?php endif; ?></td></tr>
      <?php endforeach; ?>
    </table>
    <h2 style="margin-top:18px">Add a person</h2>
    <form method="post" action="account.php" class="row">
      <input type="hidden" name="csrf" value="<?= $csrf ?>"><input type="hidden" name="do" value="add_user">
      <label>Email<input type="email" name="email" required></label>
      <label>Name (optional)<input name="name" maxlength="80"></label>
      <label>Role<select name="role"><option value="observer">Observer</option><option value="admin">Admin</option></select></label>
      <div><button class="cl-btn">Add and email a link</button></div>
    </form>
    <p class="muted">Observers can upload and review their own sightings. Admins can also add people and turn accounts off. Turning someone off signs out all their phones.</p>
  </div>
  <?php endif; ?>

<?php elseif ($setToken === '' || !$linkUser): ?>
  <div class="card">
    <h2>Sign in</h2>
    <form method="post" action="account.php">
      <input type="hidden" name="csrf" value="<?= $csrf ?>"><input type="hidden" name="do" value="login">
      <label>Email<input type="email" name="email" autocomplete="username" required></label>
      <label>Password<input type="password" name="password" autocomplete="current-password" required></label>
      <button class="cl-btn">Sign in</button>
    </form>
  </div>
  <div class="card">
    <h2>Set or reset password</h2>
    <p class="muted">New to Critter Log, or forgot your password? Enter the email you were added with and we will send a link.</p>
    <form method="post" action="account.php">
      <input type="hidden" name="csrf" value="<?= $csrf ?>"><input type="hidden" name="do" value="request_link">
      <label>Email<input type="email" name="email" autocomplete="username" required></label>
      <button class="cl-btn cl-btn-dark">Email me a link</button>
    </form>
  </div>
<?php endif; ?>
</main>
</body>
</html>
