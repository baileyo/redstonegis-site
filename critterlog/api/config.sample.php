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

    // Pilot: only these email addresses may upload records (lowercase).
    'allowed_observers' => ['you@example.com'],

    // Sender for review emails. Must be an address on a domain hosted at DreamHost.
    'mail_from' => 'critterlog@redstonegis.com',

    'base_url' => 'https://redstonegis.com/critterlog',

    // Species shown at a rounded location (about 1 km) on the public map.
    'sensitive_species' => ['BHSH', 'MTLI'],

    // How long a review link works, in days.
    'review_days' => 30,
];
