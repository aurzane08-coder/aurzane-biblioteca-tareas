<?php
// Centro de control del admin (15/12/2026). Solo administradores (sesión de AURZANE ID + es_admin()).
//  - estado: automatizaciones de GitHub, vídeos de los cursos, apps y campaña a colegios, en un solo JSON.
//  - pedir: deja una acción en la cola (reintentar una tarea, generar una lección, lanzar una tanda...). La ejecutan
//    los trabajadores de GitHub (control.yml de cada repositorio) en su siguiente pasada y anotan el resultado.
//  - colegios_pausar / colegios_activar: se aplican al momento (archivo «activo» de privado-colegios).
// Nunca guarda ni devuelve correos de colegios: solo cifras.
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store');
// 24/12/2026: el token también puede venir en el cuerpo ({"token": ...}, como datos.php) por si el servidor no pasa la
// cabecera Authorization, y cada rechazo deja su motivo (sin token ni datos personales) en privado-ai/control/acceso.json
// y en la respuesta («motivo»), para saber a la primera si es la sesión, Supabase o la lista de administradores.
$cuerpo_in = file_get_contents('php://input');
$in_tk = json_decode($cuerpo_in, true) ?: [];
$tk = trim(preg_replace('/^Bearer\s+/i', '', $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? (function_exists('getallheaders') ? (array_change_key_case(getallheaders())['authorization'] ?? '') : '')));
if (!$tk && is_string($in_tk['token'] ?? null)) $tk = trim($in_tk['token']);
$motivo = 'sin_token'; $cod = 0;
if ($tk) {
  $ch = curl_init('https://chtfpqwrrarfdjcivlad.supabase.co/rest/v1/rpc/es_admin');
  curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 15, CURLOPT_POSTFIELDS => '{}',
    CURLOPT_HTTPHEADER => ['apikey: sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw', 'Authorization: Bearer ' . $tk, 'Content-Type: application/json']]);
  $resp = trim((string)curl_exec($ch)); $cod = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE); $err = curl_error($ch);
  if ($cod === 200 && $resp === 'true') $motivo = '';
  elseif ($cod === 200) $motivo = 'no_admin (es_admin=' . substr($resp, 0, 10) . ')';
  elseif (!$cod) $motivo = 'supabase_sin_respuesta: ' . substr($err, 0, 80);
  else { $j = json_decode($resp, true); $motivo = 'supabase_' . $cod . ': ' . substr(preg_replace('/[^\w .:,()\/-]/u', '', (string)(($j['code'] ?? '') . ' ' . ($j['message'] ?? $j['msg'] ?? $j['error'] ?? substr($resp, 0, 80)))), 0, 120); }
}
if ($motivo !== '') {
  $fa = dirname(__DIR__, 2) . '/privado-ai/control/acceso.json';
  $l = is_file($fa) ? (json_decode((string)file_get_contents($fa), true) ?: []) : [];
  $l[] = ['fecha' => gmdate('Y-m-d H:i'), 'motivo' => $motivo, 'http' => $cod];
  @file_put_contents($fa, json_encode(array_slice($l, -30), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); @chmod($fa, 0600);
  http_response_code(403); echo json_encode(['error' => 'Solo para administradores de AURZANE', 'motivo' => $motivo], JSON_UNESCAPED_UNICODE); exit;
}

$raiz = dirname(__DIR__, 2);                       // www/aurzane.com
$ctl = "$raiz/privado-ai/control"; $col = "$raiz/privado-colegios";
if (!is_dir($ctl)) @mkdir($ctl, 0700, true);
$leer = fn($f, $d = []) => is_file($f) ? (json_decode(file_get_contents($f), true) ?: $d) : $d;
$in = $in_tk;
$acc = $in['accion'] ?? 'estado';

if ($acc === 'colegios_pausar') { @unlink("$col/activo"); echo '{"ok":true,"activo":false}'; exit; }
if ($acc === 'colegios_activar') { @touch("$col/activo"); if (is_file("$col/pausa.json")) { @mkdir(dirname(__DIR__, 2) . '/eliminar'); @rename("$col/pausa.json", dirname(__DIR__, 2) . '/eliminar/colegios-pausa-' . gmdate('YmdHi') . '.json'); } echo '{"ok":true,"activo":true}'; exit; }

if ($acc === 'kit') {
  // 20/12/2026: kit de YouTube de un vídeo (título, descripción, comentario fijado, etiquetas y subtítulos) para copiarlo en Studio
  $sl = preg_replace('/[^a-z0-9-]/', '', strtolower((string)($in['slug'] ?? '')));
  $d = "$ctl/yt/$sl";
  if (!$sl || !is_file("$d/youtube.json")) { http_response_code(404); echo '{"error":"Ese vídeo aún no tiene kit en el servidor"}'; exit; }
  echo json_encode(['youtube' => json_decode(file_get_contents("$d/youtube.json"), true),
    'srt' => is_file("$d/subtitulos.srt") ? file_get_contents("$d/subtitulos.srt") : null,
    'shorts' => count(glob("$d/short-*.mp4") ?: [])], JSON_UNESCAPED_UNICODE);
  exit;
}

if ($acc === 'pedir') {
  // solo acciones conocidas, con datos limpios
  $tipo = (string)($in['tipo'] ?? '');
  $repo = preg_replace('/[^a-z0-9-]/', '', strtolower((string)($in['repo'] ?? '')));
  $ok = ['reintentar' => 1, 'lanzar' => 1, 'generar_leccion' => 1, 'colegios_tanda' => 1, 'compilar_app' => 1];
  if (!isset($ok[$tipo])) { http_response_code(400); echo '{"error":"Acción desconocida"}'; exit; }
  $d = ['id' => bin2hex(random_bytes(6)), 'tipo' => $tipo, 'repo' => $repo, 'fecha' => gmdate('Y-m-d H:i'),
        'run' => (int)($in['run'] ?? 0), 'workflow' => preg_replace('/[^A-Za-z0-9._-]/', '', (string)($in['workflow'] ?? '')),
        'leccion' => preg_replace('/[^a-z0-9-]/', '', strtolower((string)($in['leccion'] ?? ''))), 'n' => max(1, min(250, (int)($in['n'] ?? 30))),
        'texto' => mb_substr(trim(strip_tags((string)($in['texto'] ?? ''))), 0, 140)];
  if ($tipo === 'colegios_tanda') $d['repo'] = 'aurzane-biblioteca-tareas';
  if ($tipo === 'generar_leccion') $d['repo'] = 'aurzane';
  $f = "$ctl/acciones.json"; $fp = fopen($f, 'c+'); flock($fp, LOCK_EX);
  $l = json_decode(stream_get_contents($fp) ?: '', true) ?: [];
  $l[] = $d; $l = array_slice($l, -200);
  ftruncate($fp, 0); rewind($fp); fwrite($fp, json_encode($l, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); fflush($fp);
  flock($fp, LOCK_UN); fclose($fp); @chmod($f, 0600);
  echo json_encode(['ok' => true, 'id' => $d['id']]); exit;
}

// ---------- estado
$out = ['generado' => gmdate('Y-m-d H:i'), 'automatizaciones' => [], 'videos' => $leer("$ctl/videos.json", null), 'apps' => $leer("$ctl/apps.json", null)];
foreach (glob("$ctl/auto-*.json") ?: [] as $f) { $x = $leer($f, null); if ($x) $out['automatizaciones'][] = $x; }
// cola de acciones con su resultado (los trabajadores escriben hechas-<repo>.json)
$hechas = []; foreach (glob("$ctl/hechas-*.json") ?: [] as $f) $hechas += $leer($f);
$out['acciones'] = array_map(function ($a) use ($hechas) { $a['resultado'] = $hechas[$a['id']] ?? null; return $a; }, array_slice(array_reverse($leer("$ctl/acciones.json")), 0, 30));
// campaña a colegios: solo cifras
$cat = $leer("$col/catalogo.json"); $env = $leer("$col/enviados.json"); $bajas = $leer("$col/bajas.json");
$hoy = gmdate('Y-m-d'); $dias = []; $paises = []; $err = 0; $hoy_n = 0;
foreach ($env as $m => $x) {
  $f = substr($x['fecha'] ?? '', 0, 10); if (!$f) continue;
  if (!empty($x['error'])) { $err++; continue; }
  $dias[$f] = ($dias[$f] ?? 0) + 1; $p = $x['pais'] ?? '?'; $paises[$p] = ($paises[$p] ?? 0) + 1;
  if ($f === $hoy) $hoy_n++;
}
ksort($dias); arsort($paises);
$pend = 0; $pp = [];
foreach ($cat as $c) { if (isset($env[$c['correo']]) || isset($bajas[$c['correo']])) continue; $pend++; $pp[$c['pais']] = ($pp[$c['pais']] ?? 0) + 1; }
arsort($pp);
$sol = $leer("$raiz/privado-colegios/solicitudes.json");
$out['colegios'] = ['catalogo' => count($cat), 'enviados' => array_sum($dias), 'enviados_hoy' => $hoy_n, 'errores' => $err, 'bajas' => count($bajas),
  'pendientes' => $pend, 'pendientes_por_pais' => array_slice($pp, 0, 20, true), 'enviados_por_pais' => $paises,
  'por_dia' => array_slice($dias, -21, null, true), 'activo' => is_file("$col/activo"), 'pausa' => is_file("$col/pausa.json") ? json_decode(file_get_contents("$col/pausa.json"), true) : null,
  'tope_hoy' => (int)min(250, 50 + 10 * floor((time() - (is_file("$col/activo") ? filemtime("$col/activo") : time())) / 86400)),
  'ultimo_envio' => $dias ? array_key_last($dias) : null,
  'solicitudes' => count($sol), 'solicitudes_nuevas' => count(array_filter($sol, fn($s) => ($s['estado'] ?? 'nueva') === 'nueva'))];
echo json_encode($out, JSON_UNESCAPED_UNICODE);
