<?php
// Review page linked from the Critter Log email: edit each sighting, then submit it to the map.
declare(strict_types=1);
require __DIR__ . '/api/lib.php';

$token = (string) ($_GET['t'] ?? $_POST['t'] ?? '');
if (!preg_match('/^[0-9a-f]{48}$/', $token)) { http_response_code(404); exit('This review link is not valid.'); }

$pdo = db();
$species = species_list();
$load = $pdo->prepare('SELECT * FROM observations WHERE review_token = ? ORDER BY observed_at');
$load->execute([$token]);
$rows = $load->fetchAll();
if (!$rows) { http_response_code(404); exit('Nothing to review here. The records may have been deleted.'); }
if ((int) $rows[0]['review_expires'] < now_ms()) { http_response_code(410); exit('This review link has expired.'); }

$message = '';
$mapLink = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $now = now_ms();
    $upd = $pdo->prepare('UPDATE observations SET obs_type=?, species_code=?, species_name=?, count=?, notes=?,
        lat=?, lon=?, status=?, updated_at=?, published_at=? WHERE obs_id=? AND review_token=?');
    $del = $pdo->prepare('DELETE FROM observations WHERE obs_id=? AND review_token=?');
    $published = 0; $deleted = 0; $kept = 0;
    foreach ($rows as $row) {
        $id = $row['obs_id'];
        $f = $_POST['r'][$id] ?? null;
        if (!is_array($f)) continue;
        $action = $f['action'] ?? 'draft';
        if ($action === 'delete') { $del->execute([$id, $token]); $deleted++; continue; }
        $type = in_array($f['obs_type'] ?? '', ['roadkill', 'live'], true) ? $f['obs_type'] : 'unknown';
        $code = isset($species[$f['species_code'] ?? '']) ? $f['species_code'] : 'UNKN';
        $count = max(1, min(999, (int) ($f['count'] ?? 1)));
        $notes = mb_substr(trim((string) ($f['notes'] ?? '')), 0, 2000);
        $lat = is_numeric($f['lat'] ?? null) ? (float) $f['lat'] : null;
        $lon = is_numeric($f['lon'] ?? null) ? (float) $f['lon'] : null;
        $status = $action === 'publish' ? 'published' : 'draft';
        $pubAt = $status === 'published' ? ($row['published_at'] ?: $now) : null;
        $upd->execute([$type, $code, $species[$code], $count, $notes, $lat, $lon, $status, $now, $pubAt, $id, $token]);
        $status === 'published' ? $published++ : $kept++;
    }
    $message = "Saved. $published on the map, $kept kept as draft, $deleted deleted.";
    $load->execute([$token]);
    $rows = $load->fetchAll();
    // Offer to open the results map with this drive's published sightings highlighted.
    $newIds = [];
    foreach ($rows as $row) {
        if ($row['status'] === 'published' && $row['lat'] !== null && $row['lon'] !== null) $newIds[] = $row['obs_id'];
    }
    if ($newIds) $mapLink = './?new=' . implode(',', $newIds);
}

$markers = [];
foreach ($rows as $row) {
    if ($row['lat'] !== null && $row['lon'] !== null) {
        $markers[] = ['id' => $row['obs_id'], 'lat' => (float) $row['lat'], 'lon' => (float) $row['lon'],
            'label' => $row['species_name'] . ' (' . $row['obs_type'] . ')'];
    }
}
?><!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review sightings | Critter Log</title>
<link rel="icon" type="image/svg+xml" href="assets/critterlog-mark.svg">
<meta name="theme-color" content="#141414">
<meta name="robots" content="noindex">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Overpass:wght@400;600;700;800;900&display=swap">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<link rel="stylesheet" href="assets/brand.css">
<style>
  main { max-width: 820px; margin: 0 auto; padding: 16px; }
  #map { height: 320px; border-radius: 12px; margin-bottom: 12px; }
  .card { background: #fff; border-radius: 12px; padding: 14px 16px; margin-bottom: 14px; box-shadow: 0 1px 3px rgba(30,43,36,.12); scroll-margin-top: 12px; }
  .card h2 { font-size: 16px; margin: 0 0 4px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .num { width: 24px; height: 24px; border-radius: 50%; background: var(--accent); border: 2px solid var(--ink); font-size: 12px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; }
  .meta { color: var(--muted); font-size: 13px; margin-bottom: 10px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }
  label { font-size: 13px; font-weight: 600; color: var(--ink); display: block; }
  select, input, textarea { margin-top: 3px; font-size: 16px; }
  textarea { min-height: 48px; }
  .status { margin-left: auto; font-size: 12px; font-weight: 600; border-radius: 99px; padding: 2px 9px; }
  .published { background: #D5ECF0; color: #155666; } .draft { background: #F3E3C2; color: var(--accent-ink); }
  button.cl-btn { font-size: 18px; padding: 14px 20px; width: 100%; border-radius: 10px; position: sticky; bottom: 12px; box-shadow: 0 4px 14px rgba(30,43,36,.25); }
  .msg { background: #D5ECF0; padding: 10px 14px; border-radius: 10px; margin-bottom: 14px; }
  .hint { font-size: 13px; color: var(--muted); margin: 0 0 14px; }
  .cl-header .cl-word { font-size: 26px; }
  dialog.ask { border: 0; border-radius: 14px; padding: 0; max-width: 360px; width: calc(100% - 32px); box-shadow: 0 12px 40px rgba(0,0,0,.35); }
  dialog.ask::backdrop { background: rgba(20,20,20,.55); }
  .ask-head { background: var(--ink); color: var(--paper); padding: 14px 18px; display: flex; align-items: center; gap: 10px; }
  .ask-head img { width: 32px; height: 32px; }
  .ask-head b { font-family: var(--display); font-weight: 900; font-size: 19px; line-height: 1.15; }
  .ask-body { padding: 14px 18px 18px; }
  .ask-body p { margin: 0 0 14px; color: var(--muted); font-size: 14px; }
  .ask-btns { display: flex; gap: 10px; }
  .ask-btns .cl-btn { flex: 1; text-align: center; font-size: 17px; padding: 12px; }
  .ask-btns .no { background: #fff; color: var(--ink); border: 2px solid var(--ink); }
</style>
</head>
<body>
<header class="cl-header">
  <a href="./"><img src="assets/critterlog-sign.svg" alt="Critter Log map"></a>
  <h1 class="cl-word">Review <span><?= count($rows) ?> sighting<?= count($rows) === 1 ? '' : 's' ?></span></h1>
  <a class="cl-by" href="./">Critter Log map</a>
</header>
<main>
<?php if ($message): ?><div class="msg"><?= h($message) ?> <a href="<?= h($mapLink ?: './') ?>">See the map</a></div><?php endif; ?>
<?php if ($mapLink): $n = count($newIds); ?>
<dialog class="ask" id="ask" aria-labelledby="ask-title">
  <div class="ask-head"><img src="assets/critterlog-sign.svg" alt=""><b id="ask-title">Do you want to see it on the map?</b></div>
  <div class="ask-body">
    <p><?= $n ?> sighting<?= $n === 1 ? ' is' : 's are' ?> now on the Critter Log map. Yours will be highlighted alongside everyone else's.</p>
    <div class="ask-btns">
      <a class="cl-btn" id="ask-yes" href="<?= h($mapLink) ?>">Yes</a>
      <form method="dialog" style="flex:1;display:flex"><button class="cl-btn no" style="flex:1" value="no">No</button></form>
    </div>
  </div>
</dialog>
<?php endif; ?>
<div id="map"></div>
<p class="hint">Drag a marker to fix a location. Choose "Submit to map" to publish a sighting, then press Save.</p>
<form method="post">
<input type="hidden" name="t" value="<?= h($token) ?>">
<?php foreach ($rows as $i => $row): $id = h($row['obs_id']); ?>
  <div class="card" id="card-<?= $id ?>">
    <h2><span class="num"><?= $i + 1 ?></span> <?= h(local_time((int) $row['observed_at'])) ?>
      <span class="status <?= h($row['status']) ?>"><?= $row['status'] === 'published' ? 'On the map' : 'Draft' ?></span></h2>
    <div class="meta">
      <?= $row['lat'] !== null ? 'GPS ' . h(number_format((float) $row['lat'], 5) . ', ' . number_format((float) $row['lon'], 5))
          . ($row['gps_accuracy_m'] !== null ? ' &plusmn;' . (int) round((float) $row['gps_accuracy_m']) . ' m' : '') : 'No GPS fix: drag the marker or type a location' ?>
      <?= $row['species_spoken'] ? ' &middot; heard: &ldquo;' . h($row['species_spoken']) . '&rdquo;' : '' ?>
    </div>
    <div class="grid">
      <label>Type
        <select name="r[<?= $id ?>][obs_type]">
          <?php foreach (['roadkill' => 'Roadkill', 'live' => 'Live', 'unknown' => 'Unknown'] as $v => $t): ?>
            <option value="<?= $v ?>"<?= $row['obs_type'] === $v ? ' selected' : '' ?>><?= $t ?></option>
          <?php endforeach; ?>
        </select></label>
      <label>Species
        <select name="r[<?= $id ?>][species_code]">
          <?php foreach ($species as $code => $name): ?>
            <option value="<?= h($code) ?>"<?= $row['species_code'] === $code ? ' selected' : '' ?>><?= h($name) ?></option>
          <?php endforeach; ?>
        </select></label>
      <label>How many
        <input type="number" min="1" max="999" name="r[<?= $id ?>][count]" value="<?= (int) $row['count'] ?>"></label>
      <label>Latitude
        <input name="r[<?= $id ?>][lat]" id="lat-<?= $id ?>" value="<?= h($row['lat'] === null ? '' : (string) $row['lat']) ?>"></label>
      <label>Longitude
        <input name="r[<?= $id ?>][lon]" id="lon-<?= $id ?>" value="<?= h($row['lon'] === null ? '' : (string) $row['lon']) ?>"></label>
      <label>Action
        <select name="r[<?= $id ?>][action]">
          <option value="publish" selected>Submit to map</option>
          <option value="draft">Keep as draft</option>
          <option value="delete">Delete</option>
        </select></label>
    </div>
    <label style="margin-top:10px">Notes
      <textarea name="r[<?= $id ?>][notes]"><?= h($row['notes']) ?></textarea></label>
  </div>
<?php endforeach; ?>
<button type="submit" class="cl-btn cl-btn-dark">Save</button>
</form>
</main>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const markers = <?= json_encode($markers) ?>;
const map = L.map('map');
const streets = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 19, attribution: '&copy; OpenStreetMap contributors' }).addTo(map);
const imagery = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
  maxZoom: 19, attribution: 'Imagery &copy; Esri' });
L.control.layers({ 'Streets': streets, 'Imagery': imagery }).addTo(map);
const bounds = [];
markers.forEach((m, i) => {
  const icon = L.divIcon({ className: 'cl-pin-draft', iconSize: [30, 30], iconAnchor: [15, 15],
    html: '<svg width="30" height="30" viewBox="0 0 28 28"><circle cx="14" cy="14" r="11.5" fill="#F2B705" stroke="#141414" stroke-width="2"/>'
      + '<text x="14" y="18.5" text-anchor="middle" font-size="12" font-weight="700" fill="#141414" font-family="Overpass, sans-serif">' + (i + 1) + '</text></svg>' });
  const mk = L.marker([m.lat, m.lon], { draggable: true, icon }).addTo(map).bindTooltip((i + 1) + '. ' + m.label);
  mk.on('dragend', () => {
    const p = mk.getLatLng();
    document.getElementById('lat-' + m.id).value = p.lat.toFixed(6);
    document.getElementById('lon-' + m.id).value = p.lng.toFixed(6);
  });
  mk.on('click', () => document.getElementById('card-' + m.id).scrollIntoView({ behavior: 'smooth' }));
  bounds.push([m.lat, m.lon]);
});
if (bounds.length) map.fitBounds(bounds, { maxZoom: 15, padding: [30, 30] });
else map.setView([39.38, -107.2], 9); // Roaring Fork Valley
const ask = document.getElementById('ask');
if (ask) { if (ask.showModal) ask.showModal(); else ask.setAttribute('open', ''); document.getElementById('ask-yes').focus(); }
</script>
</body>
</html>
