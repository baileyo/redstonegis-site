<?php
// GET /critterlog/api/observations.php            -> GeoJSON of published sightings
// GET /critterlog/api/observations.php?format=csv -> the same as CSV (for ArcGIS or Excel)
// Optional filters: type=roadkill|live, species=MUDE, from=YYYY-MM-DD, to=YYYY-MM-DD
// Observer emails are never included. Sensitive species are rounded to about 1 km.
declare(strict_types=1);
require __DIR__ . '/lib.php';

$c = config();
$sensitive = $c['sensitive_species'] ?? [];
$where = ["status = 'published'", 'lat IS NOT NULL', 'lon IS NOT NULL'];
$args = [];
if (in_array($_GET['type'] ?? '', ['roadkill', 'live'], true)) { $where[] = 'obs_type = ?'; $args[] = $_GET['type']; }
if (preg_match('/^[A-Z]{3,4}$/', $_GET['species'] ?? '')) { $where[] = 'species_code = ?'; $args[] = $_GET['species']; }
foreach (['from' => '>=', 'to' => '<'] as $p => $op) {
    if (preg_match('/^\d{4}-\d{2}-\d{2}$/', $_GET[$p] ?? '')) {
        $t = strtotime($_GET[$p] . ' 00:00:00 America/Denver') + ($p === 'to' ? 86400 : 0);
        $where[] = "observed_at $op ?"; $args[] = $t * 1000;
    }
}
$stmt = db()->prepare('SELECT obs_id, observed_at, lat, lon, gps_accuracy_m, obs_type, species_code, species_name,
    count, notes, road_name, milepost, source FROM observations WHERE ' . implode(' AND ', $where)
    . ' ORDER BY observed_at DESC LIMIT 20000');
$stmt->execute($args);

$out = [];
foreach ($stmt->fetchAll() as $r) {
    $rounded = in_array($r['species_code'], $sensitive, true);
    $lat = (float) $r['lat']; $lon = (float) $r['lon'];
    if ($rounded) { $lat = round($lat, 2); $lon = round($lon, 2); }
    $out[] = [
        'obs_id' => $r['obs_id'],
        'observed_at' => iso((int) $r['observed_at']),
        'obs_type' => $r['obs_type'],
        'species_code' => $r['species_code'],
        'species_name' => $r['species_name'],
        'count' => (int) $r['count'],
        'notes' => $r['notes'],
        'gps_accuracy_m' => $r['gps_accuracy_m'] === null ? null : round((float) $r['gps_accuracy_m']),
        'location_rounded' => $rounded,
        'road_name' => $r['road_name'],
        'milepost' => $r['milepost'] === null ? null : (float) $r['milepost'],
        'source' => $r['source'],
        'lat' => $lat, 'lon' => $lon,
    ];
}

header('Cache-Control: public, max-age=60');
if (($_GET['format'] ?? '') === 'csv') {
    header('Content-Type: text/csv');
    header('Content-Disposition: attachment; filename="critterlog_observations.csv"');
    header('Access-Control-Allow-Origin: *');
    $f = fopen('php://output', 'w');
    fputcsv($f, ['obs_id', 'observed_at', 'obs_type', 'species_code', 'species_name', 'count', 'notes',
        'gps_accuracy_m', 'location_rounded', 'road_name', 'milepost', 'source', 'lat', 'lon']);
    foreach ($out as $o) { $o['location_rounded'] = $o['location_rounded'] ? 'yes' : 'no'; fputcsv($f, array_values($o)); }
    exit;
}

$features = array_map(function ($o) {
    $lat = $o['lat']; $lon = $o['lon']; unset($o['lat'], $o['lon']);
    return ['type' => 'Feature', 'geometry' => ['type' => 'Point', 'coordinates' => [$lon, $lat]], 'properties' => $o];
}, $out);
json_out(['type' => 'FeatureCollection', 'features' => $features]);
