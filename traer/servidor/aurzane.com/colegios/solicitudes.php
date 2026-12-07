<?php
// Solicitudes de colegios para el admin (admin_orden, 06/12/2026). Solo administradores (sesión de AURZANE ID + es_admin()).
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store');
$tk = preg_replace('/^Bearer\s+/i', '', $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '');
$ch = curl_init('https://chtfpqwrrarfdjcivlad.supabase.co/rest/v1/rpc/es_admin');
curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 15, CURLOPT_POSTFIELDS => '{}',
  CURLOPT_HTTPHEADER => ['apikey: sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw', 'Authorization: Bearer ' . $tk, 'Content-Type: application/json']]);
if (!$tk || trim((string)curl_exec($ch)) !== 'true') { http_response_code(403); echo '{"error":"Solo para administradores de AURZANE"}'; exit; }
$in = json_decode(file_get_contents('php://input'), true) ?: [];
$f = dirname(__DIR__, 2) . '/privado-colegios/solicitudes.json';
if (!is_dir(dirname($f))) @mkdir(dirname($f), 0700, true);
$fp = fopen($f, 'c+'); flock($fp, LOCK_EX);
$l = json_decode(stream_get_contents($fp) ?: '', true) ?: [];
if (($in['accion'] ?? '') === 'archivar_colegio' && is_array($in['colegio'] ?? null)) {   // copia antes de eliminar un colegio (nunca se pierde nada)
  flock($fp, LOCK_UN); fclose($fp);
  $g = dirname(__DIR__, 2) . '/privado-colegios/colegios-eliminados.json';
  $e = json_decode(@file_get_contents($g) ?: '[]', true) ?: [];
  $e[] = ['fecha' => gmdate('Y-m-d H:i'), 'colegio' => $in['colegio'], 'accesos' => $in['accesos'] ?? []];
  file_put_contents($g, json_encode($e, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX); @chmod($g, 0600);
  echo '{"ok":true}'; exit;
}
if (($in['accion'] ?? '') === 'bienvenida') {   // correo al colegio cuando la administración le da acceso (06/12/2026)
  flock($fp, LOCK_UN); fclose($fp);
  $correo = strtolower(trim((string)($in['correo'] ?? ''))); $codigo = preg_replace('/[^a-z0-9-]/', '', strtolower((string)($in['codigo'] ?? '')));
  if (!filter_var($correo, FILTER_VALIDATE_EMAIL) || !$codigo) { http_response_code(400); echo '{"error":"Faltan el correo o el código del colegio."}'; exit; }
  $g = dirname(__DIR__, 2) . '/privado-colegios/bienvenidas.json';
  $env = json_decode(@file_get_contents($g) ?: '{}', true) ?: [];
  $clave = $correo . '|' . $codigo;
  if (isset($env[$clave]) && empty($in['reenviar'])) { echo json_encode(['ok' => true, 'ya' => $env[$clave]]); exit; }
  $e = fn($x) => htmlspecialchars((string)$x, ENT_QUOTES, 'UTF-8');
  $col = mb_substr(trim(strip_tags((string)($in['colegio'] ?? 'tu colegio'))), 0, 160); $nom = mb_substr(trim(strip_tags((string)($in['nombre'] ?? ''))), 0, 120);
  // enlace personal de activación (07/12/2026, colegios8.sql): solo quien recibe este correo puede activar el acceso
  $act = preg_replace('/[^a-f0-9]/', '', strtolower((string)($in['activar'] ?? '')));
  $panel = 'https://ovp.aurzane.com/colegio.html' . (strlen($act) >= 24 ? '?activar=' . $act : ''); $enlace = 'https://ovp.aurzane.com/portal.html?inst=' . $codigo;
  $paso = fn($n, $t, $d) => '<tr><td style="vertical-align:top;padding:0 12px 14px 0"><span style="display:inline-block;width:26px;height:26px;border-radius:50%;background:#1F3B33;color:#fff;text-align:center;line-height:26px;font-weight:bold">' . $n . '</span></td><td style="padding-bottom:14px"><b>' . $t . '</b><br>' . $d . '</td></tr>';
  $html = '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.6;color:#222;max-width:600px">'
    . '<p>Hola' . ($nom ? ', ' . $e($nom) : '') . ':</p>'
    . '<p>¡Buenas noticias! Hemos aprobado el acceso de <b>' . $e($col) . '</b> a <b>AURZANE OVP</b>, la plataforma de orientación vocacional-profesional. Ya puedes empezar.</p><table>'
    . $paso(1, 'Activa tu acceso', '<a href="' . $panel . '" style="display:inline-block;background:#1F3B33;color:#fff;text-decoration:none;padding:10px 18px;border-radius:8px;font-weight:bold;margin:4px 0">Activar mi acceso al panel</a><br>Es un enlace personal: no lo reenvíes. Por seguridad, el panel de tu colegio solo se abre con la cuenta que lo active.')
    . $paso(2, 'Entra con este mismo correo', 'Crea tu cuenta AURZANE ID con <b>' . $e($correo) . '</b> (o entra con Google con ese correo). Si ya tienes cuenta, solo inicia sesión. Después entrarás siempre por <a href="https://ovp.aurzane.com/colegio.html">ovp.aurzane.com/colegio.html</a>. Si otra persona de tu equipo necesita acceso, escríbenos y le enviaremos su propio enlace.')
    . $paso(3, 'Comparte el enlace con tus estudiantes', 'Cada estudiante crea su cuenta desde <a href="' . $enlace . '">' . $enlace . '</a> y queda vinculado a tu colegio. En el panel tienes el enlace y un código QR para copiar o proyectar.')
    . $paso(4, 'Sigue su avance y descarga los informes', 'Verás quién empezó y quién terminó. El informe completo aparece cuando el estudiante decide compartirlo con el colegio, y lo descargas en PDF o Word.')
    . $paso(5, 'Personaliza el membrete', 'En «Personaliza el membrete de tu colegio» eliges el color, subes el escudo y la firma de vuestro orientador u orientadora.')
    . '</table><p><b>Te adjuntamos la guía de AURZANE OVP en PDF</b>, con capturas del panel y del portal del estudiante, para tu equipo y para compartir con tus estudiantes. También puedes abrirla aquí: <a href="https://ovp.aurzane.com/guias/guia-aurzane-ovp-es.pdf">guía en español</a> · <a href="https://ovp.aurzane.com/guias/guia-aurzane-ovp-en.pdf">guide in English</a>.</p>'
    . '<p><b>De regalo para tu equipo:</b> el cuaderno práctico <a href="https://nexus.aurzane.com/cuadernos/ansiedad-frente-a-los-examenes.pdf">«Ansiedad frente a los exámenes»</a> (PDF), con autoevaluación, hojas de trabajo imprimibles y un plan para el día del examen. Podéis compartirlo con estudiantes y familias.</p>'
    . '<p>Si tienes una duda o una idea, usa «Escríbenos» en tu panel o responde a este correo.</p>'
    . '<p style="font-size:14px;color:#555;background:#F5F3EE;border-radius:8px;padding:12px 14px">AURZANE OVP es gratuito para tu colegio. Si en algún momento quieres apoyar el proyecto para que siga creciendo, puedes hacerlo de forma voluntaria. Es totalmente opcional y no cambia nada en vuestro acceso.<br><a href="https://ko-fi.com/adriansan7" style="display:inline-block;margin-top:10px;background:#0F1530;color:#ffffff;text-decoration:none;padding:9px 16px;border-radius:8px;font-weight:bold">&#9749; Apoyar a AURZANE en Ko-fi</a></p>'
    . '<p>Un saludo,<br>Adrián Sánchez Samaniego<br>Psicólogo clínico · AURZANE OVP<br><a href="https://aurzane.com">aurzane.com</a> · @aurzane</p>'
    . '<hr style="border:none;border-top:1px solid #ddd;margin:22px 0"><p style="font-size:13px;color:#666"><b>English:</b> your school <b>' . $e($col) . '</b> now has access to AURZANE OVP. Activate your access with your personal link (do not forward it): ' . $panel . ' and sign in with an AURZANE ID created with this same email (' . $e($correo) . '). Then share this link with your students: ' . $enlace . '. The attached PDF guide is in Spanish; the English version is here: https://ovp.aurzane.com/guias/guia-aurzane-ovp-en.pdf AURZANE OVP is free for your school; if you ever wish to support the project, you can do so voluntarily at https://ko-fi.com/adriansan7 (entirely optional).</p></div>';
  // guía en PDF adjunta (06/12/2026): la publica .github/workflows/guia-ovp.yml en ovp.aurzane.com/guias/
  $guia = dirname(__DIR__, 3) . '/ovp.aurzane.com/public_html/guias/guia-aurzane-ovp-es.pdf';
  $asunto = '=?UTF-8?B?' . base64_encode('Ya tienes acceso a AURZANE OVP · ' . $col) . '?=';
  $cab = "MIME-Version: 1.0\r\nFrom: AURZANE <hola@aurzane.com>\r\nReply-To: hola@aurzane.com\r\nBcc: aurzane08@gmail.com\r\n";
  if (is_file($guia) && filesize($guia) < 8 * 1048576) {
    $lim = 'az' . bin2hex(random_bytes(12));
    $cuerpo = "--$lim\r\nContent-Type: text/html; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($html))
      . "--$lim\r\nContent-Type: application/pdf; name=\"Guia-AURZANE-OVP.pdf\"\r\nContent-Transfer-Encoding: base64\r\nContent-Disposition: attachment; filename=\"Guia-AURZANE-OVP.pdf\"\r\n\r\n"
      . chunk_split(base64_encode(file_get_contents($guia))) . "--$lim--\r\n";
    $ok = @mail($correo, $asunto, $cuerpo, $cab . "Content-Type: multipart/mixed; boundary=\"$lim\"\r\n", '-fhola@aurzane.com');
  } else {
    $ok = @mail($correo, $asunto, $html, $cab . "Content-Type: text/html; charset=UTF-8\r\n", '-fhola@aurzane.com');
  }
  if ($ok) { $env[$clave] = gmdate('Y-m-d H:i'); file_put_contents($g, json_encode($env, JSON_PRETTY_PRINT), LOCK_EX); @chmod($g, 0600); }
  echo json_encode(['ok' => (bool)$ok, 'enviado' => $ok ? $env[$clave] : null]); exit;
}
if (($in['accion'] ?? '') === 'estado') {
  $i = (int)($in['n'] ?? -1); $e = $in['estado'] ?? '';
  if (isset($l[$i]) && in_array($e, ['nueva', 'atendida', 'descartada'], true)) {
    $l[$i]['estado'] = $e; $l[$i]['cambio'] = gmdate('Y-m-d H:i');
    if (isset($in['nota'])) $l[$i]['nota'] = mb_substr(trim(strip_tags((string)$in['nota'])), 0, 500);
    ftruncate($fp, 0); rewind($fp); fwrite($fp, json_encode($l, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); fflush($fp);
  }
}
flock($fp, LOCK_UN); fclose($fp);
$out = []; foreach ($l as $i => $x) { unset($x['ip']); $x['n'] = $i; $out[] = $x; }
echo json_encode(['solicitudes' => array_reverse($out)], JSON_UNESCAPED_UNICODE);
