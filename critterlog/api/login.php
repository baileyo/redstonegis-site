<?php
// POST /critterlog/api/login.php
// Body: {"email": "...", "password": "...", "device": "Pixel 8"}
// Returns {"token": "...", "email": "...", "name": "...", "role": "..."}. The app keeps the token and
// sends it as X-Critterlog-Token on every upload. Sign out or revoke the phone on account.php.
declare(strict_types=1);
require __DIR__ . '/lib.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') json_out(['error' => 'POST only'], 405);
$body = json_decode((string) file_get_contents('php://input'), true);
if (!is_array($body)) json_out(['error' => 'Body must be JSON'], 400);

[$user, $err] = check_password((string) ($body['email'] ?? ''), (string) ($body['password'] ?? ''));
if (!$user) {
    usleep(400000);
    json_out(['error' => $err], 401);
}
$token = issue_app_token($user['user_id'], (string) ($body['device'] ?? 'Phone'));
json_out([
    'token' => $token,
    'email' => $user['email'],
    'name' => $user['display_name'] ?? '',
    'role' => $user['role'],
]);
