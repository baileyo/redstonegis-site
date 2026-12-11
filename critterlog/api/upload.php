<?php
// POST /critterlog/api/upload.php
// Header: X-Critterlog-Token: <token from login.php>   (signed-in user; records belong to that account)
//   or, older app versions: X-Upload-Key: <one of upload_keys> plus "observer_email" in the body.
//   Set 'allow_upload_key' => false in the config to turn the shared key off once every phone signs in.
// Body: {"records": [ {obs_id, observed_at (epoch ms), lat, lon, ...} ]}
// Saves new records as drafts and emails the observer one review link for the batch.
declare(strict_types=1);
require __DIR__ . '/lib.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') json_out(['error' => 'POST only'], 405);
$c = config();

$body = json_decode((string) file_get_contents('php://input'), true);
if (!is_array($body)) json_out(['error' => 'Body must be JSON'], 400);

if (!empty($_SERVER['HTTP_X_CRITTERLOG_TOKEN'])) {
    // Signed-in account: the records belong to it, whatever the body says.
    $user = app_user();
    if (!$user) json_out(['error' => 'Your sign-in has expired or was turned off. Sign in again.', 'signed_out' => true], 401);
    $email = $user['email'];
} else {
    if (($c['allow_upload_key'] ?? true) === false) json_out(['error' => 'Sign in to upload.', 'signed_out' => true], 401);
    $key = $_SERVER['HTTP_X_UPLOAD_KEY'] ?? '';
    $okKey = false;
    foreach ($c['upload_keys'] ?? [] as $k) if ($key !== '' && hash_equals((string) $k, $key)) $okKey = true;
    if (!$okKey) json_out(['error' => 'Bad upload key'], 401);

    $email = strtolower(trim((string) ($body['observer_email'] ?? '')));
    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) json_out(['error' => 'observer_email is missing or invalid'], 400);
    $allowed = array_map('strtolower', $c['allowed_observers'] ?? []);
    if ($allowed && !in_array($email, $allowed, true)) json_out(['error' => 'This email is not on the pilot list'], 403);
}

$records = $body['records'] ?? [];
if (!is_array($records) || count($records) === 0) json_out(['error' => 'No records'], 400);
if (count($records) > 200) json_out(['error' => 'Send at most 200 records at a time'], 413);

$species = species_list();
$pdo = db();
$token = bin2hex(random_bytes(24));
$expires = now_ms() + (int) ($c['review_days'] ?? 30) * 86400 * 1000;
$now = now_ms();
$accepted = [];
$skipped = [];

$num = fn($v) => ($v === null || $v === '') ? null : (is_numeric($v) ? 0 + $v : null);
$str = fn($v, int $max) => mb_substr(trim((string) ($v ?? '')), 0, $max);

$find = $pdo->prepare('SELECT status, observer_email FROM observations WHERE obs_id = ?');
$insert = $pdo->prepare('INSERT INTO observations
    (obs_id, observer_email, observed_at, lat, lon, gps_accuracy_m, speed_kmh, heading_deg, fix_age_ms,
     obs_type, species_code, species_name, species_spoken, count, notes, status, source, device_trip_id,
     review_token, review_expires, created_at, updated_at)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,\'draft\',?,?,?,?,?,?)');
$update = $pdo->prepare('UPDATE observations SET observed_at=?, lat=?, lon=?, gps_accuracy_m=?, speed_kmh=?,
    heading_deg=?, fix_age_ms=?, obs_type=?, species_code=?, species_name=?, species_spoken=?, count=?, notes=?,
    device_trip_id=?, review_token=?, review_expires=?, updated_at=? WHERE obs_id=?');

$pdo->beginTransaction();
foreach ($records as $r) {
    $id = strtolower((string) ($r['obs_id'] ?? ''));
    if (!preg_match('/^[0-9a-f-]{36}$/', $id)) { $skipped[] = ['obs_id' => $id, 'reason' => 'bad obs_id']; continue; }
    $observedAt = (int) ($r['observed_at'] ?? 0);
    if ($observedAt <= 0) { $skipped[] = ['obs_id' => $id, 'reason' => 'bad observed_at']; continue; }
    $lat = $num($r['lat'] ?? null);
    $lon = $num($r['lon'] ?? null);
    if ($lat !== null && ($lat < -90 || $lat > 90)) $lat = null;
    if ($lon !== null && ($lon < -180 || $lon > 180)) $lon = null;
    $type = in_array($r['obs_type'] ?? '', ['roadkill', 'live'], true) ? $r['obs_type'] : 'unknown';
    $code = isset($species[$r['species_code'] ?? '']) ? $r['species_code'] : 'UNKN';
    $count = max(1, min(999, (int) ($r['count'] ?? 1)));
    $vals = [
        $observedAt, $lat, $lon, $num($r['gps_accuracy_m'] ?? null), $num($r['speed_kmh'] ?? null),
        $num($r['heading_deg'] ?? null), $num($r['fix_age_ms'] ?? null), $type, $code, $species[$code],
        $str($r['species_spoken'] ?? '', 255), $count, $str($r['notes'] ?? '', 2000),
        $str($r['device_trip_id'] ?? '', 36) ?: null,
    ];

    $find->execute([$id]);
    $existing = $find->fetch();
    if ($existing) {
        if ($existing['observer_email'] !== $email) { $skipped[] = ['obs_id' => $id, 'reason' => 'belongs to another observer']; continue; }
        if ($existing['status'] !== 'draft') { $accepted[] = $id; continue; } // already reviewed; phone can mark it uploaded
        $update->execute(array_merge($vals, [$token, $expires, $now, $id]));
    } else {
        $source = $str($r['source'] ?? 'voice_app', 24) ?: 'voice_app';
        $insert->execute(array_merge([$id, $email], array_slice($vals, 0, 13),
            [$source, $vals[13], $token, $expires, $now, $now]));
    }
    $accepted[] = $id;
}
$pdo->commit();

// Email one review link for everything that is still a draft in this batch.
$drafts = $pdo->prepare("SELECT obs_id, observed_at, obs_type, species_name, count FROM observations
    WHERE review_token = ? AND status = 'draft' ORDER BY observed_at");
$drafts->execute([$token]);
$rows = $drafts->fetchAll();
$mailed = false;
if ($rows) {
    $base = rtrim($c['base_url'], '/');
    $link = $base . '/review.php?t=' . $token;
    $n = count($rows);
    $items = '';
    foreach ($rows as $row) {
        $rk = $row['obs_type'] === 'roadkill';
        $sym = $rk ? '<span style="color:#D0451B">&#9670;</span>'
            : ($row['obs_type'] === 'live' ? '<span style="color:#1F7A8C">&#9679;</span>' : '<span style="color:#8A8A8A">&#9679;</span>');
        $type = $row['obs_type'] === 'unknown' ? 'type not recorded' : $row['obs_type'];
        $items .= '<tr><td style="padding:6px 0;border-bottom:1px solid #E6E6E0;font-size:15px;color:#141414">' . $sym . '&nbsp; <b>'
            . h($row['species_name']) . ' &times; ' . (int) $row['count'] . '</b> &middot; ' . h($type)
            . '<br><span style="font-size:13px;color:#5A5A5A">' . h(local_time((int) $row['observed_at'])) . '</span></td></tr>';
    }
    $title = "$n sighting" . ($n > 1 ? 's' : '') . ' to review';
    $html = email_html($title, $base,
        '<p style="margin:0 0 12px;font-size:15px;color:#141414">You logged these with Critter Log:</p>'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0">' . $items . '</table>'
        . '<p style="margin:22px 0"><a href="' . h($link) . '" style="display:inline-block;background:#F2B705;color:#141414;'
        . 'font-weight:700;font-size:17px;text-decoration:none;padding:13px 22px;border-radius:10px">Review and submit &rarr;</a></p>'
        . '<p style="margin:0;font-size:13px;line-height:1.5;color:#5A5A5A">Nothing appears on the public map until you submit it. This link works for '
        . (int) ($c['review_days'] ?? 30) . ' days.</p>');
    $mailed = send_mail($email, "Critter Log: review $n sighting" . ($n > 1 ? 's' : ''), $html);
}

json_out(['accepted' => $accepted, 'skipped' => $skipped, 'review_email_sent' => $mailed]);
