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
    $mark = h($base . '/assets/critterlog-pin-96.png');
    return '<!DOCTYPE html><html><body style="margin:0;padding:0;background:#F5F2EA">'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F5F2EA"><tr><td align="center" style="padding:20px 10px">'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#FFFFFF;border-radius:12px;overflow:hidden;font-family:Arial,Helvetica,sans-serif">'
        . '<tr><td style="background:#1E2B24;padding:14px 22px"><table role="presentation" cellpadding="0" cellspacing="0"><tr>'
        . '<td style="padding-right:10px"><img src="' . $mark . '" width="32" height="32" alt="" style="display:block"></td>'
        . '<td style="font-family:\'Arial Narrow\',Arial,sans-serif;font-weight:bold;font-size:24px;letter-spacing:1px;color:#F5F2EA">CRITTER <span style="color:#E8A33D">LOG</span></td>'
        . '</tr></table></td></tr>'
        . '<tr><td style="padding:22px 24px 26px">'
        . '<h1 style="margin:0 0 14px;font-family:\'Arial Narrow\',Arial,sans-serif;font-size:26px;line-height:1.15;color:#1E2B24">' . h($title) . '</h1>'
        . $body . '</td></tr>'
        . '<tr><td style="background:#F5F2EA;padding:12px 24px;font-size:12px;color:#5A635C">Critter Log &middot; a Redstone GIS project &middot; '
        . '<a href="' . h($base . '/') . '" style="color:#5A635C">see the map</a></td></tr>'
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
