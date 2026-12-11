# Critter Log server

Server side of the Critter Log app ([baileyo/critterlog](https://github.com/baileyo/critterlog)).
Plain PHP 8 + MySQL, deployed with the rest of redstonegis.com.

| File | What it does |
| --- | --- |
| `api/upload.php` | The app posts records here. Saves them as drafts and emails the observer one review link. |
| `review.php` | The page the email links to: map with draggable markers, edit each record, submit to map, keep or delete. |
| `api/observations.php` | Published records as GeoJSON (default) or CSV (`?format=csv`). Filters: `type`, `species`, `from`, `to`. |
| `species.json` | Same species list as the app. |
| `api/config.sample.php` | Template for the server config, which lives outside the web folder. |
| `assets/` | Brand: `brand.css` (palette and type shared by the map and review page), the mark as SVG, and PNGs for email and phone home screens. |

The table is created automatically on the first request.

## One-time DreamHost setup

1. DreamHost panel → **Websites → MySQL Databases**: create a database (e.g. `critterlog`) and a user. Note the hostname (e.g. `mysql.redstonegis.com`).
2. DreamHost panel → **Mail**: make sure `critterlog@redstonegis.com` (or the sender you pick) is a valid address on the domain, so review emails aren't flagged.
3. Copy `api/config.sample.php` to `~/critterlog_config.php` on the server (your home folder, next to `redstonegis.com/`, not inside it) and fill it in: database details, a long random upload key, and your email in `allowed_observers`.
4. In the Critter Log app, open **Upload settings** and enter your email and the same upload key.

## Local testing

```
CRITTERLOG_CONFIG=/path/to/test_config.php CRITTERLOG_MAIL_LOG=/tmp/mail.log php -S 127.0.0.1:8099
```
A config with `'db_dsn' => 'sqlite:/tmp/cl.db'` works for testing; emails are written to the log file instead of sent.
