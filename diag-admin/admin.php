<?php
// Diagnóstico del admin (24/12/2026). Se ejecuta en SiteGround por SSH. Solo imprime códigos HTTP,
// tamaños y textos de error de Supabase enmascarados: nunca tokens, claves, correos ni IPs.
$raiz = getenv('HOME') . '/www/aurzane.com';
$ocultar = function ($s) {
  $s = preg_replace('/eyJ[A-Za-z0-9_\-\.]+/', '[jwt]', $s);
  $s = preg_replace('/sb_(publishable|secret)_[A-Za-z0-9_\-]+/', '[clave]', $s);
  $s = preg_replace('/[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+/', '[correo]', $s);
  $s = preg_replace('/\b\d{1,3}(\.\d{1,3}){3}\b/', '[ip]', $s);
  $s = preg_replace('/\b([0-9a-f]{1,4}:){3,}[0-9a-f:]+\b/i', '[ip]', $s);
  return substr(preg_replace('/\s+/', ' ', $s), 0, 300);
};
$http = function ($url, $cab, $cuerpo = '{}') use ($ocultar) {
  $ch = curl_init($url);
  curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 20, CURLOPT_POSTFIELDS => $cuerpo, CURLOPT_HTTPHEADER => $cab]);
  $r = curl_exec($ch); $c = curl_getinfo($ch, CURLINFO_HTTP_CODE); $e = curl_error($ch); $t = round(curl_getinfo($ch, CURLINFO_TOTAL_TIME), 2);
  return "HTTP $c ({$t}s)" . ($e ? " curl: " . $ocultar($e) : '') . " cuerpo: " . $ocultar((string)$r);
};
$pk = 'sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw';
$sb = 'https://chtfpqwrrarfdjcivlad.supabase.co';
echo "== Supabase desde el servidor ==\n";
echo "es_admin sin token:          " . $http("$sb/rest/v1/rpc/es_admin", ["apikey: $pk", 'Content-Type: application/json']) . "\n";
echo "es_admin con token inválido: " . $http("$sb/rest/v1/rpc/es_admin", ["apikey: $pk", 'Authorization: Bearer x', 'Content-Type: application/json']) . "\n";
echo "auth/v1/settings:            "; $ch = curl_init("$sb/auth/v1/settings"); curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 20, CURLOPT_HTTPHEADER => ["apikey: $pk"]]); $r = curl_exec($ch); echo 'HTTP ' . curl_getinfo($ch, CURLINFO_HTTP_CODE) . "\n";
echo "\n== Nuestros PHP sin sesión (debe ser 401/403 limpio) ==\n";
foreach (['/panel/control.php' => '{"accion":"estado"}', '/panel/datos.php' => '{"token":""}', '/ai/api.php' => ''] as $p => $b)
  echo str_pad($p, 22) . $http("https://aurzane.com$p", ['Content-Type: application/json', 'Authorization: Bearer x'], $b) . "\n";
echo "\n== Cómo comprueban la sesión datos.php y api.php ==\n";
foreach (['public_html/panel/datos.php', 'public_html/ai/api.php', 'public_html/panel/control.php'] as $f) {
  $x = @file_get_contents("$raiz/$f");
  if ($x === false) { echo "$f: NO EXISTE\n"; continue; }
  preg_match_all('#supabase\.co(/[a-z0-9/_]+)#i', $x, $m);
  echo "$f: " . strlen($x) . " bytes, modificado " . gmdate('Y-m-d H:i', filemtime("$raiz/$f")) . ", rutas Supabase: " . implode(' ', array_unique($m[1])) . ", sintaxis: " . trim(shell_exec('php -l ' . escapeshellarg("$raiz/$f") . ' 2>&1 | head -1 | sed "s#.*/##"')) . "\n";
}
echo "\n== privado-ai/control ==\n";
$ctl = "$raiz/privado-ai/control";
echo "carpeta: " . (is_dir($ctl) ? 'existe, permisos ' . substr(sprintf('%o', fileperms($ctl)), -4) : 'NO EXISTE') . "\n";
foreach (glob("$ctl/*.json") ?: [] as $f) {
  $j = json_decode(file_get_contents($f), true);
  echo str_pad(basename($f), 34) . str_pad(filesize($f), 9, ' ', STR_PAD_LEFT) . " B  " . gmdate('Y-m-d H:i', filemtime($f)) . "  " . ($j === null ? 'JSON NO VÁLIDO: ' . json_last_error_msg() : 'JSON ok') . "\n";
}
foreach (['privado-ai/panel.json', 'privado-colegios/catalogo.json', 'privado-colegios/enviados.json', 'privado-colegios/bajas.json', 'privado-colegios/solicitudes.json'] as $f) {
  $p = "$raiz/$f"; if (!is_file($p)) { echo "$f: no existe\n"; continue; }
  $j = json_decode(file_get_contents($p), true);
  echo str_pad($f, 34) . str_pad(filesize($p), 9, ' ', STR_PAD_LEFT) . " B  " . gmdate('Y-m-d H:i', filemtime($p)) . "  " . ($j === null ? 'JSON NO VÁLIDO: ' . json_last_error_msg() : 'JSON ok') . "\n";
}
echo "\n== Registros de errores PHP (últimas líneas, enmascaradas) ==\n";
foreach (['public_html/panel/error_log', 'public_html/ai/error_log', 'public_html/error_log'] as $f) {
  $p = "$raiz/$f"; if (!is_file($p)) continue;
  echo "-- $f (" . gmdate('Y-m-d H:i', filemtime($p)) . ")\n";
  foreach (array_slice(file($p), -8) as $l) echo '   ' . $ocultar($l) . "\n";
}
echo "\nPHP " . PHP_VERSION . ", memory_limit " . ini_get('memory_limit') . "\n";
