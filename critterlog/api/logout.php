<?php
// POST /critterlog/api/logout.php with header X-Critterlog-Token: <token>
// Ends this phone's sign-in on the server.
declare(strict_types=1);
require __DIR__ . '/lib.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') json_out(['error' => 'POST only'], 405);
$u = app_user();
if ($u) db()->prepare('UPDATE app_tokens SET revoked_at = ? WHERE token_hash = ?')->execute([now_ms(), $u['token_hash']]);
json_out(['ok' => true]);
