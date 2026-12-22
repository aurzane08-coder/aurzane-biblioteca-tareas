<?php
// Envío del correo a colegios por Brevo (07/12/2026, texto aprobado por Adrián). Se ejecuta en el servidor (IP autorizada
// en Brevo), nunca desde GitHub. La clave llega por la entrada estándar y no se guarda en ningún archivo.
// Uso:  php enviar.php prueba <correo>     -> manda la versión ES y la PT a ese correo (asunto con [PRUEBA])
//       php enviar.php lote <n>            -> manda hasta n correos a colegios que nunca recibieron nada
//       php enviar.php estado              -> cifras (sin correos)
//       php enviar.php depurar             -> aparta direcciones que rebotan o no pueden existir (clave de Brevo por la entrada estándar)
// Reglas: cada colegio recibe un solo correo en toda la vida; nunca a quien pidió la baja; tope diario por debajo del
// plan gratis de Brevo (300/día); solo corre si existe el archivo «activo» (lo pone el admin), salvo la prueba.
$dir = __DIR__;
$modo = $argv[1] ?? 'estado';
// Tope diario (13/12/2026, Adrián: «los máximos posibles»). El plan gratis de Brevo deja 300 al día para TODO el correo de
// AURZANE: se dejan 50 para los avisos de la web. Se sube poco a poco para no quemar la reputación del dominio:
// 100 el 14/12/2026 y 25 más cada día, hasta 250. El freno de seguridad (rebotes, bajas, spam) sigue igual.
// 20/12/2026: tras la pausa por rebotes, la subida vuelve a empezar cada vez que se reanuda: 50 el primer día y 10 más cada día.
$desde = is_file("$dir/activo") ? filemtime("$dir/activo") : time();
$TOPE_DIA = (int)min(250, 50 + 10 * floor((time() - $desde) / 86400));
$sec_f = "$dir/secreto.txt";
if (!is_file($sec_f)) { file_put_contents($sec_f, bin2hex(random_bytes(32))); chmod($sec_f, 0600); }
$sec = trim(file_get_contents($sec_f));
$leer = fn($f, $d = []) => is_file("$dir/$f") ? (json_decode(file_get_contents("$dir/$f"), true) ?: $d) : $d;
$guardar = function ($f, $v) use ($dir) { file_put_contents("$dir/$f.tmp", json_encode($v, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); rename("$dir/$f.tmp", "$dir/$f"); chmod("$dir/$f", 0600); };

$cat = $leer('catalogo.json'); $env = $leer('enviados.json'); $bajas = $leer('bajas.json');
// 22/12/2026 (Adrián, opción C): solo se envía a direcciones de listas oficiales actualizadas recientemente; las listas viejas
// traían muchas direcciones que ya no existen (13 % de rebotes). La fecha mínima se puede cambiar en desde_fuente.txt.
$DESDE_F = is_file("$dir/desde_fuente.txt") ? trim(file_get_contents("$dir/desde_fuente.txt")) : '2025-01-01';
$reciente = fn($c) => ($c['fecha_fuente'] ?? '') >= $DESDE_F;
$hoy = gmdate('Y-m-d');
$hoy_n = count(array_filter($env, fn($x) => empty($x['error']) && substr($x['fecha'] ?? '', 0, 10) === $hoy));

if ($modo === 'estado') {
  $pend = array_filter($cat, fn($c) => !isset($env[$c['correo']]) && !isset($bajas[$c['correo']]));
  $pp = []; foreach ($pend as $c) $pp[$c['pais']] = ($pp[$c['pais']] ?? 0) + 1; arsort($pp);
  $pr = []; foreach ($pend as $c) if ($reciente($c)) $pr[$c['pais']] = ($pr[$c['pais']] ?? 0) + 1; arsort($pr);
  $pa = []; foreach ($pend as $c) { $a = substr($c['fecha_fuente'] ?? '', 0, 4) ?: 'sin fecha'; $pa[$c['pais']][$a] = ($pa[$c['pais']][$a] ?? 0) + 1; }
  echo json_encode(['catalogo' => count($cat), 'enviados' => count(array_filter($env, fn($x) => empty($x['error']))), 'descartados' => count(array_filter($env, fn($x) => !empty($x['error']))), 'enviados_hoy' => $hoy_n, 'tope_dia' => $TOPE_DIA, 'bajas' => count($bajas),
    'pendientes' => count($pend), 'pendientes_por_pais' => $pp, 'desde_fuente' => $DESDE_F, 'pendientes_recientes' => array_sum($pr), 'pendientes_recientes_por_pais' => $pr, 'pendientes_por_anio_de_la_fuente' => $pa, 'activo' => is_file("$dir/activo"), 'pausa' => $leer('pausa.json', null)], JSON_UNESCAPED_UNICODE) . "\n";
  exit;
}

if ($modo === 'limpiar') {   // 20/12/2026: marca de una vez las direcciones cuyo dominio no tiene servidor de correo (no envía nada)
  $mx = []; $n = 0; $dom_n = 0;
  foreach ($cat as $c) {
    $m = strtolower($c['correo']); if (isset($env[$m]) || isset($bajas[$m])) continue;
    $dom = substr(strrchr($m, '@') ?: '', 1);
    if (!isset($mx[$dom])) { $mx[$dom] = $dom !== '' && (checkdnsrr($dom, 'MX')); $dom_n++; }
    if (!$mx[$dom]) { $env[$m] = ['fecha' => gmdate('Y-m-d H:i'), 'pais' => $c['pais'], 'error' => 'sin_correo']; $n++; }
  }
  $guardar('enviados.json', $env);
  echo "Revisados $dom_n dominios: $n direcciones sin servidor de correo apartadas (" . count(array_filter($mx, fn($v) => !$v)) . " dominios muertos).\n";
  exit;
}

if ($modo === 'depurar') {   // 22/12/2026 (Adrián: «hacer una limpia de correos que no existen»): no envía nada
  // 1) rebotes reales de Brevo (30 días): esas direcciones quedan marcadas y, si el dominio no existe o no recibe correo,
  //    se apartan también las demás direcciones pendientes de ese dominio
  $key = trim((string)fgets(STDIN));
  $rebotes = []; $dom_malo = [];
  foreach (['hardBounces', 'blocked', 'invalid', 'softBounces'] as $ev) {
    for ($off = 0; $off < 10000; $off += 2500) {
      $ch = curl_init("https://api.brevo.com/v3/smtp/statistics/events?limit=2500&offset=$off&days=30&event=$ev&tags=colegios-latam");
      curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 30, CURLOPT_HTTPHEADER => ["api-key: $key", 'accept: application/json']]);
      $r = json_decode((string)curl_exec($ch), true) ?: []; curl_close($ch);
      $evs = $r['events'] ?? [];
      foreach ($evs as $x) {
        $m = strtolower($x['email'] ?? ''); if (!$m) continue;
        $rebotes[$m] = $rebotes[$m] ?? ['ev' => $ev, 'razon' => substr((string)($x['reason'] ?? ''), 0, 160)];
        if (preg_match('/domain|host|dns|no mx|unrouteable|not found|does not exist|no such/i', (string)($x['reason'] ?? '')) && preg_match('/domain|host|dns|mx|unrouteable/i', (string)($x['reason'] ?? '')))
          $dom_malo[substr(strrchr($m, '@') ?: '', 1)] = 1;
      }
      if (count($evs) < 2500) break;
    }
  }
  // las de rebote suave solo cuentan si se repiten como definitivas: se dejan en la lista pero no se marcan
  $marc = 0; $porPais = []; $envPais = [];
  foreach ($env as $m => $x) if (empty($x['error'])) $envPais[$x['pais'] ?? '?'] = ($envPais[$x['pais'] ?? '?'] ?? 0) + 1;
  foreach ($rebotes as $m => $r) {
    if ($r['ev'] === 'softBounces') continue;
    if (isset($env[$m]) && empty($env[$m]['rebote'])) { $env[$m]['rebote'] = $r['ev']; $marc++; $porPais[$env[$m]['pais'] ?? '?'] = ($porPais[$env[$m]['pais'] ?? '?'] ?? 0) + 1; }
  }
  // 2) direcciones pendientes que no pueden existir
  $TYPO = ['gmial.com', 'gmal.com', 'gmail.co', 'gmail.con', 'gmai.com', 'gnail.com', 'hotmial.com', 'hotmal.com', 'hotmail.co', 'hotmail.con', 'hotmil.com', 'homail.com', 'yaho.com', 'yahoo.co', 'yahoo.con', 'outlok.com', 'outlook.co', 'hotmail.es.', 'gmail.com.co', 'gmail.es'];
  $mx = []; $apart = ['formato' => 0, 'errata' => 0, 'sin_correo' => 0, 'dominio_rebota' => 0];
  foreach ($cat as $c) {
    $m = strtolower(trim($c['correo'])); if (isset($env[$m]) || isset($bajas[$m])) continue;
    $dom = substr(strrchr($m, '@') ?: '', 1); $motivo = '';
    if (!filter_var($m, FILTER_VALIDATE_EMAIL) || preg_match('/\.\.|^\.|\.@|@.*_|\s/', $m) || !preg_match('/\.[a-z]{2,}$/', $dom)) $motivo = 'formato';
    elseif (in_array($dom, $TYPO, true)) $motivo = 'errata';
    elseif (isset($dom_malo[$dom])) $motivo = 'dominio_rebota';
    else {
      if (!isset($mx[$dom])) {
        $r = @dns_get_record($dom, DNS_MX) ?: [];
        $ok = false; foreach ($r as $x) if (!empty($x['target']) && $x['target'] !== '.' && $x['target'] !== 'localhost') $ok = true;
        $mx[$dom] = $ok;
      }
      if (!$mx[$dom]) $motivo = 'sin_correo';
    }
    if ($motivo) { $env[$m] = ['fecha' => gmdate('Y-m-d H:i'), 'pais' => $c['pais'], 'error' => $motivo]; $apart[$motivo]++; }
  }
  $guardar('enviados.json', $env);
  $tasa = []; foreach ($porPais as $p => $k) $tasa[$p] = "$k de " . ($envPais[$p] ?? 0);
  $GRATIS = '/@(gmail|googlemail|hotmail|outlook|live|yahoo|ymail|icloud|me|msn|aol|protonmail|uol|bol|terra|ig|zipmail)\./';
  $tipo = ['rebotes' => ['gratuito' => 0, 'propio' => 0], 'enviados' => ['gratuito' => 0, 'propio' => 0], 'pendientes' => ['gratuito' => 0, 'propio' => 0]];
  foreach ($env as $m => $x) if (empty($x['error'])) { $t = preg_match($GRATIS, $m) ? 'gratuito' : 'propio'; $tipo['enviados'][$t]++; if (!empty($x['rebote'])) $tipo['rebotes'][$t]++; }
  foreach ($cat as $c) { $m = strtolower(trim($c['correo'])); if (!isset($env[$m]) && !isset($bajas[$m])) $tipo['pendientes'][preg_match($GRATIS, $m) ? 'gratuito' : 'propio']++; }
  echo json_encode(['rebotes_brevo_30_dias' => count(array_filter($rebotes, fn($r) => $r['ev'] !== 'softBounces')), 'rebotes_suaves' => count(array_filter($rebotes, fn($r) => $r['ev'] === 'softBounces')),
    'enviados_marcados_como_rebote' => $marc, 'rebotes_por_pais' => $tasa, 'dominios_que_rebotan' => count($dom_malo), 'dominios_revisados' => count($mx),
    'pendientes_apartados' => $apart, 'por_tipo_de_correo' => $tipo], JSON_UNESCAPED_UNICODE) . "\n";
  exit;
}

if ($modo === 'salud') {   // 20/12/2026: cifras de Brevo de los últimos 7 días (sin correos)
  $key = trim((string)fgets(STDIN));
  $ch = curl_init('https://api.brevo.com/v3/smtp/statistics/aggregatedReport?days=7&tag=colegios-latam');
  curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 20, CURLOPT_HTTPHEADER => ["api-key: $key", 'accept: application/json']]);
  $st = json_decode((string)curl_exec($ch), true) ?: []; curl_close($ch);
  echo json_encode(array_intersect_key($st, array_flip(['requests', 'delivered', 'hardBounces', 'softBounces', 'opens', 'uniqueOpens', 'clicks', 'uniqueClicks', 'spamReports', 'unsubscribed', 'blocked', 'invalid']))) . "\n";
  exit;
}

$key = trim((string)fgets(STDIN));
if (!$key) { fwrite(STDERR, "Falta la clave de Brevo\n"); exit(1); }

function e($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }

function correo($c, $sec, $prueba = false) {
  $pt = ($c['idioma'] ?? 'es') === 'pt';
  $col = trim(preg_replace('/\s+/', ' ', (string)$c['colegio']));
  if ($col !== '' && mb_strtoupper($col) === $col) $col = preg_replace_callback('/\b(De|Del|La|Las|Los|Y|E|En|Da|Do|Dos|Das)\b/u', fn($m) => mb_strtolower($m[0]), mb_convert_case(mb_strtolower($col), MB_CASE_TITLE));
  $col = $col ?: ($pt ? 'sua escola' : 'su colegio');
  $baja = 'https://aurzane.com/colegios/baja.php?e=' . rawurlencode($c['correo']) . '&t=' . substr(hash_hmac('sha256', strtolower($c['correo']), $sec), 0, 24);
  $sol = 'https://aurzane.com/colegios/?utm_source=correo&utm_medium=email&utm_campaign=colegios-latam#contacto';
  $guias = 'https://mind.aurzane.com/guias/?utm_source=correo&utm_medium=email&utm_campaign=colegios-latam';
  $T = $pt ? [
    'asunto' => "Orientação vocacional gratuita para os alunos de $col",
    'saludo' => "Prezada equipe de orientação e direção de $col:",
    'intro' => 'Escrevo da AURZANE OVP, uma plataforma de orientação vocacional 100 % online, criada e supervisionada por um psicólogo clínico, que oferecemos à sua escola sem nenhum custo.',
    'h1' => 'Para os alunos', 'l1' => ['Avaliações de interesses, aptidões, hábitos de estudo e autoconceito, pelo celular ou computador e no seu ritmo.', 'Um relatório completo que aparece automaticamente ao terminar, com os cursos que combinam com o seu perfil e onde poderiam trabalhar.', 'Um buscador de universidades, cursos e bolsas de mais de 180 países.'],
    'h2' => 'Para a escola', 'l2' => ['Um espaço próprio com link e código QR para os seus alunos.', 'Um painel onde a orientação acompanha o progresso de cada aluno, apenas da sua escola.', 'Relatórios com o brasão e as cores da escola, sem precisar corrigir nem redigir nada.'],
    'cta' => 'Solicitar acesso para a minha escola', 'cta_n' => 'Leva um minuto. A solicitação chega diretamente até nós e enviamos o seu link de ativação.',
    'hg' => 'Guias gratuitos para apoiar os alunos', 'g' => 'Também disponibilizamos os nossos guias práticos, escritos e revisados por um psicólogo clínico: ansiedade, estresse, autoestima, sono, resiliência e exercícios simples de relaxamento (em espanhol, com tradução automática no site).', 'gb' => 'Ver os guias',
    'ha' => 'Em breve: o app AURZANE', 'a' => 'Estamos prestes a lançar o nosso app para Android, com o qual cada aluno poderá montar o seu plano para a universidade: cursos, bolsas, requisitos e prazos de cada país, com avisos para não perder nenhuma data. As escolas com acesso serão as primeiras a conhecê-lo.',
    'despedida' => 'Atenciosamente,', 'pie' => 'Escrevemos uma única vez porque o seu e-mail institucional consta no cadastro público de escolas. Não voltaremos a escrever, a menos que respondam.', 'baja' => 'Não quero receber nada da AURZANE',
  ] : [
    'asunto' => "Orientación vocacional gratuita para los estudiantes de $col",
    'saludo' => "Estimado equipo del DECE y dirección de $col:",
    'intro' => 'Les escribo desde AURZANE OVP, una plataforma de orientación vocacional 100 % en línea, creada y supervisada por un psicólogo clínico, que ofrecemos a su institución sin ningún costo.',
    'h1' => 'Para sus estudiantes', 'l1' => ['Evaluaciones de intereses, aptitudes, hábitos de estudio y autoconcepto, desde el móvil o el ordenador y a su ritmo.', 'Un informe completo que aparece solo al terminar, con las carreras que encajan con su perfil y en qué podrían trabajar.', 'Un buscador de universidades, carreras y becas de más de 180 países.'],
    'h2' => 'Para el colegio', 'l2' => ['Un espacio propio con enlace y código QR para sus estudiantes.', 'Un panel donde el DECE ve el avance de cada estudiante, solo de su colegio.', 'Informes con el escudo y los colores del colegio, sin tener que corregir ni redactar nada.'],
    'cta' => 'Solicitar acceso para mi colegio', 'cta_n' => 'Toma un minuto. La solicitud nos llega directamente y les enviamos su enlace de activación.',
    'hg' => 'Guías gratuitas para acompañar a sus estudiantes', 'g' => 'También ponemos a su disposición nuestras guías prácticas, escritas y revisadas por un psicólogo clínico: ansiedad, estrés, autoestima, sueño, resiliencia y ejercicios sencillos de relajación. Pueden compartirlas con estudiantes y familias.', 'gb' => 'Ver las guías',
    'ha' => 'Próximamente: la app AURZANE', 'a' => 'Estamos a punto de lanzar nuestra app para Android, con la que cada estudiante podrá armar su plan para la universidad: carreras, becas, requisitos y plazos de cada país, con avisos para no perder ninguna fecha. Los colegios con acceso serán los primeros en conocerla.',
    'despedida' => 'Un saludo cordial,', 'pie' => 'Les escribimos una sola vez porque su correo institucional figura en el registro público de centros educativos. No volveremos a escribirles salvo que ustedes respondan.', 'baja' => 'No quiero recibir nada de AURZANE',
  ];
  $li = fn($xs) => implode('', array_map(fn($x) => '<tr><td style="vertical-align:top;padding:0 10px 8px 0;color:#C9A24B;font-weight:bold">&#8226;</td><td style="padding-bottom:8px">' . e($x) . '</td></tr>', $xs));
  $h = fn($t) => '<p style="margin:22px 0 8px;font-size:16px;font-weight:bold;color:#0F1530">' . e($t) . '</p>';
  $html = '<!doctype html><html><body style="margin:0;background:#F5F3EE;padding:24px 12px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">'
    . '<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:12px;overflow:hidden;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.6;color:#1E2650">'
    . '<tr><td style="background:#0F1530;padding:22px 28px;color:#ffffff;font-size:22px;letter-spacing:4px;font-weight:bold">AURZANE <span style="color:#EACF92;font-size:13px;letter-spacing:2px;font-weight:normal">OVP</span></td></tr>'
    . '<tr><td style="padding:28px">'
    . '<p style="margin:0 0 14px">' . e($T['saludo']) . '</p><p style="margin:0">' . e($T['intro']) . '</p>'
    . $h($T['h1']) . '<table role="presentation" cellpadding="0" cellspacing="0">' . $li($T['l1']) . '</table>'
    . $h($T['h2']) . '<table role="presentation" cellpadding="0" cellspacing="0">' . $li($T['l2']) . '</table>'
    . '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:24px 0 6px"><tr><td style="background:#C9A24B;border-radius:8px"><a href="' . e($sol) . '" style="display:inline-block;padding:13px 22px;color:#0F1530;text-decoration:none;font-weight:bold">' . e($T['cta']) . '</a></td></tr></table>'
    . '<p style="margin:0;font-size:13px;color:#5A6180">' . e($T['cta_n']) . '</p>'
    . $h($T['hg']) . '<p style="margin:0 0 6px">' . e($T['g']) . '</p><p style="margin:0"><a href="' . e($guias) . '" style="color:#8A6A28;font-weight:bold">' . e($T['gb']) . '</a></p>'
    . $h($T['ha']) . '<p style="margin:0">' . e($T['a']) . '</p>'
    . '<p style="margin:26px 0 0">' . e($T['despedida']) . '<br><b>Adrián Sánchez Samaniego</b><br>Psicólogo clínico, AURZANE OVP<br><a href="mailto:colegio@aurzane.com" style="color:#8A6A28">colegio@aurzane.com</a> | <a href="https://aurzane.com" style="color:#8A6A28">aurzane.com</a></p>'
    . '</td></tr><tr><td style="padding:16px 28px 22px;border-top:1px solid #E6E2D8;font-size:12px;line-height:1.5;color:#7A8099">' . e($T['pie']) . ' <a href="' . e($baja) . '" style="color:#7A8099">' . e($T['baja']) . '</a>.</td></tr>'
    . '</table></td></tr></table></body></html>';
  $txt = $T['saludo'] . "\n\n" . $T['intro'] . "\n\n" . $T['h1'] . ":\n- " . implode("\n- ", $T['l1']) . "\n\n" . $T['h2'] . ":\n- " . implode("\n- ", $T['l2'])
    . "\n\n" . $T['cta'] . ":\n$sol\n" . $T['cta_n'] . "\n\n" . $T['hg'] . "\n" . $T['g'] . "\n$guias\n\n" . $T['ha'] . "\n" . $T['a']
    . "\n\n" . $T['despedida'] . "\nAdrián Sánchez Samaniego\nPsicólogo clínico, AURZANE OVP\ncolegio@aurzane.com | aurzane.com\n\n______________________\n" . $T['pie'] . "\n" . $T['baja'] . ": $baja\n";
  return ['sender' => ['name' => 'Adrián Sánchez | AURZANE OVP', 'email' => 'colegio@aurzane.com'],
    'replyTo' => ['email' => 'colegio@aurzane.com', 'name' => 'AURZANE OVP'],
    'to' => [['email' => $c['correo'], 'name' => mb_substr($col, 0, 70)]],
    'subject' => ($prueba ? '[PRUEBA] ' : '') . $T['asunto'], 'htmlContent' => $html, 'textContent' => $txt,
    'headers' => ['List-Unsubscribe' => "<$baja>, <mailto:colegio@aurzane.com?subject=baja>", 'List-Unsubscribe-Post' => 'List-Unsubscribe=One-Click'],
    'tags' => ['colegios-latam']];
}

function brevo($payload, $key) {
  $ch = curl_init('https://api.brevo.com/v3/smtp/email');
  curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 30,
    CURLOPT_HTTPHEADER => ["api-key: $key", 'accept: application/json', 'content-type: application/json'],
    CURLOPT_POSTFIELDS => json_encode($payload, JSON_UNESCAPED_UNICODE)]);
  $r = curl_exec($ch); $code = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
  return [$code, json_decode((string)$r, true) ?: ['raw' => substr((string)$r, 0, 200)]];
}

if ($modo === 'prueba') {
  $para = $argv[2] ?? '';
  if (!filter_var($para, FILTER_VALIDATE_EMAIL)) { fwrite(STDERR, "Correo de prueba no válido\n"); exit(1); }
  foreach (['es' => 'Unidad Educativa de Ejemplo', 'pt' => 'Escola Estadual de Exemplo'] as $id => $nom) {
    [$code, $r] = brevo(correo(['correo' => $para, 'colegio' => $nom, 'idioma' => $id], $sec, true), $key);
    echo "prueba $id: HTTP $code " . ($code < 300 ? 'enviada' : json_encode($r)) . "\n";
  }
  exit;
}

if ($modo === 'lote') {
  if (!is_file("$dir/activo")) { echo "Envío en pausa (no existe el archivo activo). No se envía nada.\n"; exit; }
  // Freno de seguridad (límites de Brevo): más del 2 % de rebotes definitivos, 1 % de bajas o 0,2 % de quejas de spam en 7 días: se pausa solo y avisa.
  // 22/12/2026: tras reactivar (después de depurar la lista), el freno cuenta desde el día de la reactivación y no arrastra los
  // rebotes de antes de la limpieza; pasados 7 días vuelve a la ventana normal de 7 días.
  $desdeAct = gmdate('Y-m-d', $desde);
  $url = (time() - $desde < 7 * 86400) ? "https://api.brevo.com/v3/smtp/statistics/aggregatedReport?startDate=$desdeAct&endDate=" . gmdate('Y-m-d') . "&tag=colegios-latam"
                                       : 'https://api.brevo.com/v3/smtp/statistics/aggregatedReport?days=7&tag=colegios-latam';
  $ch = curl_init($url);
  curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 20, CURLOPT_HTTPHEADER => ["api-key: $key", 'accept: application/json']]);
  $st = json_decode((string)curl_exec($ch), true) ?: []; curl_close($ch);
  $req = (int)($st['requests'] ?? 0); $reb = (int)($st['hardBounces'] ?? 0); $spam = (int)($st['spamReports'] ?? 0); $bajas7 = (int)($st['unsubscribed'] ?? 0);
  // 20/12/2026: las bajas no castigan la reputación en Brevo (sí los rebotes y las quejas). Con el 1 % se paró todo el 16/12
  // por 2 bajas en 85 correos; ahora las bajas solo frenan si pasan del 3 % con al menos 200 envíos.
  if ($req >= 50 && ($reb / $req > 0.02 || $spam / $req > 0.002 || ($req >= 200 && $bajas7 / $req > 0.03))) {
    @unlink("$dir/activo");
    $guardar('pausa.json', ['fecha' => gmdate('Y-m-d H:i'), 'motivo' => "$reb rebotes, $spam quejas de spam y $bajas7 bajas en $req envíos (7 días)"]);
    echo "PAUSADO por seguridad: $reb rebotes y $spam quejas de spam en $req envíos (7 días).\n";
    @mail('aurzane08@gmail.com', '=?UTF-8?B?' . base64_encode('AURZANE: envío a colegios pausado') . '?=', "Se pausó el envío a colegios: $reb rebotes y $spam quejas de spam en $req envíos de los últimos 7 días. Revisa antes de reactivarlo.", "From: AURZANE <hola@aurzane.com>\r\nContent-Type: text/plain; charset=UTF-8\r\n", '-fhola@aurzane.com');
    exit;
  }
  $n = max(0, min((int)($argv[2] ?? 30), $TOPE_DIA - $hoy_n));
  $ok = 0; $fallos = 0;
  // reparto entre países: cada vez se elige el país al que hoy se le ha enviado menos
  $colas = [];
  foreach ($cat as $c) { $m = strtolower($c['correo']); if (!isset($env[$m]) && !isset($bajas[$m]) && $reciente($c)) $colas[$c['pais']][] = $c; }
  $hoyPais = []; foreach ($env as $x) if (substr($x['fecha'] ?? '', 0, 10) === $hoy) $hoyPais[$x['pais']] = ($hoyPais[$x['pais']] ?? 0) + 1;
  $orden = [];
  for ($i = 0; $i < $n && $colas; $i++) {
    $p = null; foreach (array_keys($colas) as $k) if ($p === null || ($hoyPais[$k] ?? 0) < ($hoyPais[$p] ?? 0)) $p = $k;
    $orden[] = array_shift($colas[$p]); $hoyPais[$p] = ($hoyPais[$p] ?? 0) + 1;
    if (!$colas[$p]) unset($colas[$p]);
  }
  // 20/12/2026: el freno paró el envío el 16/12 por rebotes (6 de 60, el 10 %): muchas direcciones del catálogo oficial son
  // de dominios que ya no reciben correo. Antes de enviar se comprueba que el dominio tenga servidor de correo (MX); si no,
  // se marca como «sin_correo» (no cuenta como envío ni se vuelve a intentar) y se pasa al siguiente.
  $mx = []; $descartados = 0;
  $colaExtra = [];
  foreach ($colas as $q) foreach ($q as $c) $colaExtra[] = $c;
  $orden = array_merge($orden, array_slice($colaExtra, 0, 3 * $n));
  foreach ($orden as $c) {
    if ($ok >= $n) break;
    $m = strtolower($c['correo']);
    if (isset($env[$m])) continue;
    $dom = substr(strrchr($m, '@') ?: '', 1);
    if (!isset($mx[$dom])) $mx[$dom] = $dom !== '' && checkdnsrr($dom, 'MX');
    if (!$mx[$dom]) { $env[$m] = ['fecha' => gmdate('Y-m-d H:i'), 'pais' => $c['pais'], 'error' => 'sin_correo']; $descartados++; continue; }
    [$code, $r] = brevo(correo($c, $sec), $key);
    if ($code >= 200 && $code < 300) {
      $env[$m] = ['fecha' => gmdate('Y-m-d H:i'), 'pais' => $c['pais'], 'id' => $r['messageId'] ?? ''];
      $ok++; $guardar('enviados.json', $env);
    } else {
      $fallos++;
      echo "fallo HTTP $code " . substr(json_encode($r), 0, 160) . "\n";
      if ($code == 401 || $code == 402 || $code == 403 || $code == 429 || $fallos >= 5) break;   // clave, cuota o bloqueo: parar
      if ($code == 400) { $env[$m] = ['fecha' => gmdate('Y-m-d H:i'), 'pais' => $c['pais'], 'error' => 'rechazado']; $guardar('enviados.json', $env); }
    }
    usleep(1500000);
  }
  if ($descartados) $guardar('enviados.json', $env);
  echo "Lote: $ok enviados, $fallos fallos, $descartados descartados (dominio sin correo); hoy van " . ($hoy_n + $ok) . " de $TOPE_DIA.\n";
}
