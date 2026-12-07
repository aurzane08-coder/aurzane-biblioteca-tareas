<?php
// Baja de los correos a colegios (07/12/2026). Enlace en cada correo: /colegios/baja.php?e=<correo>&t=<firma>.
// Acepta GET (clic) y POST (baja en un clic de Gmail/Outlook, cabecera List-Unsubscribe-Post). Nunca se vuelve a escribir.
header('Cache-Control: no-store');
$dir = dirname(__DIR__, 2) . '/privado-colegios';
$sec = trim((string)@file_get_contents($dir . '/secreto.txt'));
$e = strtolower(trim((string)($_REQUEST['e'] ?? ''))); $t = (string)($_REQUEST['t'] ?? '');
$ok = $sec && filter_var($e, FILTER_VALIDATE_EMAIL) && hash_equals(substr(hash_hmac('sha256', $e, $sec), 0, 24), $t);
if ($ok) {
  $f = $dir . '/bajas.json'; $fp = fopen($f, 'c+'); flock($fp, LOCK_EX);
  $l = json_decode(stream_get_contents($fp) ?: '', true) ?: [];
  if (!isset($l[$e])) { $l[$e] = gmdate('Y-m-d H:i'); ftruncate($fp, 0); rewind($fp); fwrite($fp, json_encode($l, JSON_PRETTY_PRINT)); }
  flock($fp, LOCK_UN); fclose($fp); @chmod($f, 0600);
}
if ($_SERVER['REQUEST_METHOD'] === 'POST') { http_response_code($ok ? 200 : 400); exit; }
?><!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Baja · AURZANE</title><style>body{margin:0;font-family:Arial,sans-serif;background:#F5F3EE;color:#151C3D;display:flex;min-height:100vh;align-items:center;justify-content:center}
.c{background:#fff;max-width:440px;margin:20px;padding:32px;border-radius:14px;box-shadow:0 2px 14px rgba(15,21,48,.08)}h1{font-size:22px;margin:0 0 10px}p{line-height:1.6;color:#3a4160}a{color:#8A6A28}</style></head>
<body><div class="c"><?php if ($ok): ?><h1>Listo, no volveremos a escribirles</h1><p>Hemos quitado <b><?= htmlspecialchars($e) ?></b> de nuestra lista. No recibirán más correos de AURZANE.</p>
<?php else: ?><h1>Enlace no válido</h1><p>No pudimos procesar la baja con este enlace. Respondan al correo con la palabra «baja» o escriban a <a href="mailto:colegio@aurzane.com">colegio@aurzane.com</a> y lo haremos a mano.</p><?php endif; ?>
<p><a href="https://aurzane.com">aurzane.com</a></p></div></body></html>
