<?php
// Setup check: /critterlog/api/health.php?key=YOUR_UPLOAD_KEY
// Shows whether the config loads and the database connects. Details only with a valid upload key.
declare(strict_types=1);
require __DIR__ . '/lib.php';
header('Content-Type: text/plain; charset=utf-8');

echo "PHP " . PHP_VERSION . "\n";
foreach (['pdo_mysql', 'mbstring', 'json'] as $ext) echo "$ext: " . (extension_loaded($ext) ? 'ok' : 'MISSING') . "\n";

$c = config();
echo "Config: loaded\n";
$key = (string) ($_GET['key'] ?? '');
$ok = false;
foreach ($c['upload_keys'] ?? [] as $k) if ($key !== '' && hash_equals((string) $k, $key)) $ok = true;
if (!$ok) { echo "Add ?key=YOUR_UPLOAD_KEY to the address to see database details.\n"; exit; }

echo "DSN: " . ($c['db_dsn'] ?? '(missing)') . "\n";
echo "DB user: " . ($c['db_user'] ?? '(missing)') . "\n";
try {
    $pdo = new PDO($c['db_dsn'], $c['db_user'] ?? null, $c['db_pass'] ?? null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
    echo "Database: connected\n";
    ensure_schema($pdo);
    $n = $pdo->query('SELECT COUNT(*) FROM observations')->fetchColumn();
    echo "Table observations: ok ($n rows)\n";
    $u = $pdo->query('SELECT COUNT(*) FROM users')->fetchColumn();
    $pw = $pdo->query('SELECT COUNT(*) FROM users WHERE password_hash IS NOT NULL')->fetchColumn();
    echo "Accounts: $u ($pw with a password)\n";
} catch (Throwable $e) {
    echo "Database: FAILED\n" . $e->getMessage() . "\n";
    if (str_contains($e->getMessage(), 'getaddrinfo') || str_contains($e->getMessage(), 'Name or service')) {
        echo "\nThe database hostname does not resolve yet. New DreamHost MySQL hostnames can take a few hours to start working; check the hostname in the panel.\n";
    }
}
echo "Mail from: " . ($c['mail_from'] ?? '(missing)') . "\n";
echo "Allowed observers: " . implode(', ', $c['allowed_observers'] ?? []) . "\n";
echo "Admins: " . implode(', ', admin_emails()) . "\n";
echo "Shared upload key (older app versions): " . ((($c['allow_upload_key'] ?? true) === false) ? 'off' : 'on') . "\n";
