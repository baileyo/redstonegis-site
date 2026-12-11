<?php
// Shared helpers for the Critter Log API. Not called directly.
declare(strict_types=1);

if (basename($_SERVER['SCRIPT_FILENAME'] ?? '') === 'lib.php') { http_response_code(404); exit; }

function config(): array {
    static $cfg = null;
    if ($cfg !== null) return $cfg;
    $paths = array_filter([
        getenv('CRITTERLOG_CONFIG') ?: null,
        dirname(__DIR__, 3) . '/critterlog_config.php', // ~/critterlog_config.php on DreamHost
    ]);
    foreach ($paths as $p) {
        if (is_file($p)) {
            try {
                $loaded = require $p;
            } catch (Throwable $e) {
                fail(500, 'critterlog_config.php has an error on line ' . $e->getLine() . ': ' . $e->getMessage());
            }
            if (!is_array($loaded)) fail(500, 'critterlog_config.php must end with "return [ ... ];"');
            $cfg = $loaded;
            return $cfg;
        }
    }
    http_response_code(500);
    header('Content-Type: text/plain');
    exit("Critter Log is not configured yet (critterlog_config.php missing).\n");
}

function db(): PDO {
    static $pdo = null;
    if ($pdo) return $pdo;
    $c = config();
    try {
        $pdo = new PDO($c['db_dsn'], $c['db_user'] ?? null, $c['db_pass'] ?? null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
        ensure_schema($pdo);
    } catch (Throwable $e) {
        error_log('Critter Log DB error: ' . $e->getMessage());
        fail(500, 'Database connection failed. Open critterlog/api/health.php?key=YOUR_UPLOAD_KEY for details.');
    }
    return $pdo;
}

/** Creates the table on first use, so setup only needs the config file. */
function ensure_schema(PDO $pdo): void {
    $pdo->exec("CREATE TABLE IF NOT EXISTS observations (
        obs_id VARCHAR(36) NOT NULL PRIMARY KEY,
        observer_email VARCHAR(190) NOT NULL,
        observed_at BIGINT NOT NULL,
        lat DOUBLE NULL,
        lon DOUBLE NULL,
        gps_accuracy_m DOUBLE NULL,
        speed_kmh DOUBLE NULL,
        heading_deg DOUBLE NULL,
        fix_age_ms BIGINT NULL,
        obs_type VARCHAR(16) NOT NULL,
        species_code VARCHAR(8) NOT NULL,
        species_name VARCHAR(80) NOT NULL,
        species_spoken VARCHAR(255) NULL,
        count INT NOT NULL DEFAULT 1,
        notes TEXT NULL,
        status VARCHAR(16) NOT NULL DEFAULT 'draft',
        source VARCHAR(24) NOT NULL DEFAULT 'voice_app',
        device_trip_id VARCHAR(36) NULL,
        road_name VARCHAR(120) NULL,
        milepost DOUBLE NULL,
        linked_media_id VARCHAR(120) NULL,
        review_token VARCHAR(64) NULL,
        review_expires BIGINT NULL,
        created_at BIGINT NOT NULL,
        updated_at BIGINT NOT NULL,
        published_at BIGINT NULL
    )");
    // Accounts. Same SQL works on MySQL and SQLite (local tests), so ids are random hex, not AUTO_INCREMENT.
    $pdo->exec("CREATE TABLE IF NOT EXISTS users (
        user_id VARCHAR(32) NOT NULL PRIMARY KEY,
        email VARCHAR(190) NOT NULL UNIQUE,
        display_name VARCHAR(80) NULL,
        password_hash VARCHAR(255) NULL,
        role VARCHAR(16) NOT NULL DEFAULT 'observer',
        active INT NOT NULL DEFAULT 1,
        failed_logins INT NOT NULL DEFAULT 0,
        locked_until BIGINT NULL,
        created_at BIGINT NOT NULL,
        last_login_at BIGINT NULL
    )");
    // One row per signed-in phone. Only a SHA-256 of the token is stored.
    $pdo->exec("CREATE TABLE IF NOT EXISTS app_tokens (
        token_hash VARCHAR(64) NOT NULL PRIMARY KEY,
        user_id VARCHAR(32) NOT NULL,
        device_name VARCHAR(80) NULL,
        created_at BIGINT NOT NULL,
        last_used_at BIGINT NULL,
        revoked_at BIGINT NULL
    )");
    // "Set your password" links (new accounts and forgotten passwords). Single use, 1 hour.
    $pdo->exec("CREATE TABLE IF NOT EXISTS password_links (
        token_hash VARCHAR(64) NOT NULL PRIMARY KEY,
        user_id VARCHAR(32) NOT NULL,
        expires_at BIGINT NOT NULL,
        used_at BIGINT NULL
    )");
}

// ---------- Accounts ----------

function admin_emails(): array {
    $c = config();
    $list = $c['admin_emails'] ?? $c['allowed_observers'] ?? [];
    return array_map(fn($e) => strtolower(trim((string) $e)), $list);
}

function find_user_by_email(string $email): ?array {
    $q = db()->prepare('SELECT * FROM users WHERE email = ?');
    $q->execute([strtolower(trim($email))]);
    return $q->fetch() ?: null;
}

function find_user(string $id): ?array {
    $q = db()->prepare('SELECT * FROM users WHERE user_id = ?');
    $q->execute([$id]);
    return $q->fetch() ?: null;
}

/** Creates the account if it does not exist yet. Returns the user row. */
function create_user(string $email, string $role = 'observer', ?string $name = null): array {
    $email = strtolower(trim($email));
    $existing = find_user_by_email($email);
    if ($existing) return $existing;
    db()->prepare('INSERT INTO users (user_id, email, display_name, role, created_at) VALUES (?,?,?,?,?)')
        ->execute([bin2hex(random_bytes(16)), $email, $name, $role, now_ms()]);
    return find_user_by_email($email);
}

/**
 * Looks up an account for sign-in or a password link. People on admin_emails or allowed_observers
 * in the config get an account made automatically the first time, so the pilot needs no manual setup.
 */
function user_for_email(string $email): ?array {
    $email = strtolower(trim($email));
    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) return null;
    $u = find_user_by_email($email);
    if ($u) return $u;
    if (in_array($email, admin_emails(), true)) return create_user($email, 'admin');
    $allowed = array_map('strtolower', config()['allowed_observers'] ?? []);
    if (in_array($email, $allowed, true)) return create_user($email, 'observer');
    return null;
}

/** Checks email + password with a lockout after repeated failures. Returns [user|null, error message]. */
function check_password(string $email, string $password): array {
    $generic = 'Email or password is wrong.';
    $u = user_for_email($email);
    if (!$u || !$u['password_hash']) {
        password_verify($password, '$2y$10$1V0kd8kX0Rra03iTIRWQduKE29E5pgGH9difD8H.zeW4Y8dF25zD.'); // similar timing
        return [null, $u ? 'No password set yet. Use "Set or reset password" first.' : $generic];
    }
    if (!(int) $u['active']) return [null, 'This account is turned off. Ask the Critter Log admin.'];
    if ($u['locked_until'] && (int) $u['locked_until'] > now_ms()) {
        return [null, 'Too many wrong passwords. Try again in 15 minutes, or reset your password.'];
    }
    if (!password_verify($password, $u['password_hash'])) {
        $fails = (int) $u['failed_logins'] + 1;
        $lock = $fails >= 5 ? now_ms() + 15 * 60 * 1000 : null;
        db()->prepare('UPDATE users SET failed_logins = ?, locked_until = ? WHERE user_id = ?')
            ->execute([$lock ? 0 : $fails, $lock, $u['user_id']]);
        return [null, $generic];
    }
    $upd = 'UPDATE users SET failed_logins = 0, locked_until = NULL, last_login_at = ?' .
        (password_needs_rehash($u['password_hash'], PASSWORD_DEFAULT) ? ', password_hash = ?' : '') . ' WHERE user_id = ?';
    $args = [now_ms()];
    if (password_needs_rehash($u['password_hash'], PASSWORD_DEFAULT)) $args[] = password_hash($password, PASSWORD_DEFAULT);
    $args[] = $u['user_id'];
    db()->prepare($upd)->execute($args);
    return [$u, ''];
}

/** New sign-in token for the phone app. The plain token is returned once and never stored. */
function issue_app_token(string $userId, string $device): string {
    $token = bin2hex(random_bytes(32));
    db()->prepare('INSERT INTO app_tokens (token_hash, user_id, device_name, created_at) VALUES (?,?,?,?)')
        ->execute([hash('sha256', $token), $userId, mb_substr(trim($device), 0, 80) ?: 'Phone', now_ms()]);
    return $token;
}

/** The signed-in user for an app request (X-Critterlog-Token header), or null. */
function app_user(): ?array {
    $token = trim((string) ($_SERVER['HTTP_X_CRITTERLOG_TOKEN'] ?? ''));
    if (!preg_match('/^[0-9a-f]{64}$/', $token)) return null;
    $q = db()->prepare('SELECT u.*, t.token_hash FROM app_tokens t JOIN users u ON u.user_id = t.user_id
        WHERE t.token_hash = ? AND t.revoked_at IS NULL');
    $q->execute([hash('sha256', $token)]);
    $u = $q->fetch();
    if (!$u || !(int) $u['active']) return null;
    db()->prepare('UPDATE app_tokens SET last_used_at = ? WHERE token_hash = ?')->execute([now_ms(), $u['token_hash']]);
    return $u;
}

/** Emails a single-use "set your password" link. */
function send_password_link(array $user, string $intro): bool {
    $c = config();
    $token = bin2hex(random_bytes(24));
    db()->prepare('INSERT INTO password_links (token_hash, user_id, expires_at) VALUES (?,?,?)')
        ->execute([hash('sha256', $token), $user['user_id'], now_ms() + 3600 * 1000]);
    $base = rtrim($c['base_url'], '/');
    $link = $base . '/account.php?set=' . $token;
    $html = email_html('Set your password', $base,
        '<p style="margin:0 0 12px;font-size:15px;line-height:1.5;color:#141414">' . h($intro) . '</p>'
        . '<p style="margin:22px 0"><a href="' . h($link) . '" style="display:inline-block;background:#F2B705;color:#141414;'
        . 'font-weight:700;font-size:17px;text-decoration:none;padding:13px 22px;border-radius:10px">Set password &rarr;</a></p>'
        . '<p style="margin:0;font-size:13px;line-height:1.5;color:#5A5A5A">This link works once, for 1 hour. '
        . 'If you did not ask for it, you can ignore this email.</p>');
    return send_mail($user['email'], 'Critter Log: set your password', $html);
}

/** Plain-text error for the browser or app, instead of a blank 500 page. */
function fail(int $code, string $msg): void {
    http_response_code($code);
    header('Content-Type: text/plain; charset=utf-8');
    echo "Critter Log: $msg\n";
    exit;
}

function now_ms(): int { return (int) floor(microtime(true) * 1000); }

function json_out($data, int $code = 200): void {
    http_response_code($code);
    header('Content-Type: application/json');
    header('Access-Control-Allow-Origin: *');
    echo json_encode($data, JSON_UNESCAPED_SLASHES);
    exit;
}

function h(?string $s): string { return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8'); }

function species_list(): array {
    static $list = null;
    if ($list === null) {
        $data = json_decode((string) file_get_contents(dirname(__DIR__) . '/species.json'), true);
        $list = [];
        foreach ($data['species'] as $s) $list[$s['code']] = $s['name'];
    }
    return $list;
}

function iso(int $ms): string { return gmdate('Y-m-d\TH:i:s\Z', intdiv($ms, 1000)); }

function local_time(int $ms): string {
    $d = new DateTime('@' . intdiv($ms, 1000));
    $d->setTimezone(new DateTimeZone('America/Denver'));
    return $d->format('M j, Y g:i A T');
}

/** Branded HTML email shell: table layout and inline styles so it renders in Gmail, Outlook and phone mail apps. */
function email_html(string $title, string $base, string $body): string {
    $mark = h($base . '/assets/critterlog-sign-96.png');
    return '<!DOCTYPE html><html><body style="margin:0;padding:0;background:#F6F6F3">'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F6F6F3"><tr><td align="center" style="padding:20px 10px">'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#FFFFFF;border-radius:12px;overflow:hidden;font-family:Arial,Helvetica,sans-serif">'
        . '<tr><td style="background:#141414;padding:14px 22px"><table role="presentation" cellpadding="0" cellspacing="0"><tr>'
        . '<td style="padding-right:10px"><img src="' . $mark . '" width="32" height="32" alt="" style="display:block"></td>'
        . '<td style="font-family:\'Arial Black\',Arial,sans-serif;font-weight:900;font-size:22px;letter-spacing:.5px;color:#FFFFFF">CRITTER <span style="color:#F2B705">LOG</span></td>'
        . '</tr></table></td></tr>'
        . '<tr><td style="padding:22px 24px 26px">'
        . '<h1 style="margin:0 0 14px;font-family:\'Arial Black\',Arial,sans-serif;font-size:24px;line-height:1.15;color:#141414">' . h($title) . '</h1>'
        . $body . '</td></tr>'
        . '<tr><td style="background:#F6F6F3;padding:12px 24px;font-size:12px;color:#5A5A5A">Critter Log &middot; a Redstone GIS project &middot; '
        . '<a href="' . h($base . '/') . '" style="color:#5A5A5A">see the map</a></td></tr>'
        . '</table></td></tr></table></body></html>';
}

function send_mail(string $to, string $subject, string $html): bool {
    $c = config();
    $headers = [
        'From: Critter Log <' . $c['mail_from'] . '>',
        'Reply-To: ' . $c['mail_from'],
        'MIME-Version: 1.0',
        'Content-Type: text/html; charset=UTF-8',
    ];
    if (getenv('CRITTERLOG_MAIL_LOG')) { // local testing
        file_put_contents(getenv('CRITTERLOG_MAIL_LOG'), "To: $to\nSubject: $subject\n\n$html\n", FILE_APPEND);
        return true;
    }
    return mail($to, $subject, $html, implode("\r\n", $headers), '-f' . $c['mail_from']);
}
