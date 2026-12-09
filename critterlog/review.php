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
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
  body { font-family: system-ui, sans-serif; margin: 0; color: #1d2a1d; background: #f6f5f0; }
  header { background: #2f4a2f; color: #fff; padding: 14px 18px; }
  header h1 { margin: 0; font-size: 20px; }
  main { max-width: 820px; margin: 0 auto; padding: 16px; }
  #map { height: 320px; border-radius: 8px; margin-bottom: 16px; }
  .card { background: #fff; border-radius: 8px; padding: 14px; margin-bottom: 14px; box-shadow: 0 1px 3px rgba(0,0,0,.12); }
  .card h2 { font-size: 16px; margin: 0 0 4px; }
  .meta { color: #666; font-size: 13px; margin-bottom: 10px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }
  label { font-size: 13px; color: #444; display: block; }
  select, input, textarea { width: 100%; box-sizing: border-box; font-size: 16px; padding: 6px; margin-top: 3px; }
  textarea { min-height: 48px; }
  .status { font-weight: 600; }
  .published { color: #2e7d32; } .draft { color: #8a6d00; }
  button { font-size: 18px; padding: 12px 20px; background: #2f4a2f; color: #fff; border: 0; border-radius: 8px; width: 100%; }
  .msg { background: #e8f5e9; padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; }
  .hint { font-size: 13px; color: #666; }
</style>
</head>
<body>
<header><h1>Critter Log: review sightings</h1></header>
<main>
<?php if ($message): ?><div class="msg"><?= h($message) ?> <a href="./">See the map</a></div><?php endif; ?>
<div id="map"></div>
<p class="hint">Drag a marker to fix a location. Choose "Submit to map" to publish a sighting, then press Save.</p>
<form method="post">
<input type="hidden" name="t" value="<?= h($token) ?>">
<?php foreach ($rows as $i => $row): $id = h($row['obs_id']); ?>
  <div class="card" id="card-<?= $id ?>">
    <h2><?= $i + 1 ?>. <?= h(local_time((int) $row['observed_at'])) ?>
      <span class="status <?= h($row['status']) ?>">(<?= $row['status'] === 'published' ? 'on the map' : 'draft' ?>)</span></h2>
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
<button type="submit">Save</button>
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
  const mk = L.marker([m.lat, m.lon], { draggable: true }).addTo(map).bindTooltip((i + 1) + '. ' + m.label);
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
</script>
</body>
</html>
