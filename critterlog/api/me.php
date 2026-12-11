<?php
// GET /critterlog/api/me.php with header X-Critterlog-Token: <token>
// Lets the app check that its sign-in is still valid.
declare(strict_types=1);
require __DIR__ . '/lib.php';

$u = app_user();
if (!$u) json_out(['error' => 'Not signed in'], 401);
json_out(['email' => $u['email'], 'name' => $u['display_name'] ?? '', 'role' => $u['role']]);
