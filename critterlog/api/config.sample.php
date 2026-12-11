<?php
// Copy this file to ~/critterlog_config.php on the DreamHost server (your home folder,
// OUTSIDE redstonegis.com/) and fill it in. It is never committed or deployed.
return [
    // DreamHost panel > Databases > MySQL: create database "critterlog" and a user for it.
    'db_dsn'  => 'mysql:host=mysql.redstonegis.com;dbname=critterlog;charset=utf8mb4',
    'db_user' => 'critterlog_user',
    'db_pass' => 'CHANGE-ME',

    // The phone app sends one of these keys with every upload. Use a long random string.
    'upload_keys' => ['CHANGE-ME-to-a-long-random-string'],

    // Pilot: only these email addresses may upload records (lowercase). Each one can set a password
    // on /critterlog/account.php and sign in on the app. More people can be added on that page.
    'allowed_observers' => ['you@example.com'],

    // Who can add people and turn accounts off on account.php. Defaults to allowed_observers.
    'admin_emails' => ['you@example.com'],

    // Older app versions (before sign-in) upload with the shared key above. Once every phone
    // has the new app and is signed in, set this to false so only signed-in accounts can upload.
    'allow_upload_key' => true,

    // Sender for review emails. Must be an address on a domain hosted at DreamHost.
    'mail_from' => 'critterlog@redstonegis.com',

    'base_url' => 'https://redstonegis.com/critterlog',

    // Species shown at a rounded location (about 1 km) on the public map.
    'sensitive_species' => ['BHSH', 'MTLI'],

    // How long a review link works, in days.
    'review_days' => 30,
];
