"""Admin más ordenado (06/12/2026, petición de Adrián). Se aplica en el servidor sobre el admin.html vivo y es repetible (marcadores).
1. «Colegios y accesos»: lista de solicitudes de colegios (aurzane.com/colegios/) con nombre, cargo, correo, teléfono y WhatsApp,
   y botones para crear el colegio con esos datos, preparar su acceso y marcarla como atendida. Antes solo se veían colegio,
   ciudad y cargo en «Resultados», sin forma de contactar. Endpoint nuevo: aurzane.com/colegios/solicitudes.php (solo admin).
2. «Resultados»: cada tabla enseña 6 filas y un botón «Ver todo»; las secciones secundarias de Google se pliegan; índice arriba
   para saltar a cada bloque.
3. «AURZANE AI › Errores»: cada error lleva su explicación y cómo se arregla (lecciones de ai/manager.py), los de extensiones
   del navegador y los de hace más de 14 días se ocultan (con botón para verlos).
4. Arreglos en archivos del servidor: el lector de libros usa pdf.js «legacy» (iPhone antiguos) y research.html no falla si
   falta el botón «arriba».
5. Imágenes desde archivo (escudo, logo, portada), dirección file:/// bloqueada, y dar de baja, reactivar o eliminar colegios.
Copia previa de cada archivo en <web>/eliminar/admin-orden-FECHA/."""
import os, re, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read() if os.path.exists(ruta) else None
    if viejo == nuevo: return False
    if viejo is not None:
        copia = os.path.join(base, 'aurzane.com', 'eliminar', 'admin-orden-' + hoy, os.path.relpath(ruta, pub))
        if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta, 'w', encoding='utf-8').write(nuevo); return True


# ---------------------------------------------------------------- 1. endpoint de solicitudes (solo administradores)
PHP = r'''<?php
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
'''
os.makedirs(os.path.join(pub, 'colegios'), exist_ok=True)
if guardar(os.path.join(pub, 'colegios', 'solicitudes.php'), PHP): print('colegios/solicitudes.php actualizado')

# ---------------------------------------------------------------- 2-3. admin.html
f = os.path.join(pub, 'admin.html')
s = open(f, encoding='utf-8').read(); t = s

PANEL = '''<!-- admin_orden: solicitudes -->
      <div class="panel" id="solPanel">
        <div class="panel-head"><h3>Solicitudes de colegios <span class="status-pill pending" id="solN" style="display:none;margin-left:6px"></span></h3><button class="btn-ghost" style="width:auto;" id="solRecargar">Actualizar</button></div>
        <p style="margin:0 0 12px;color:var(--silver-dim);font-size:.9rem;">Lo que piden los colegios desde aurzane.com/colegios/. Escríbeles por correo o WhatsApp, crea su colegio con un clic y dale acceso a su correo.</p>
        <div id="solLista"><p style="color:var(--silver-dim)">Cargando…</p></div>
      </div>
      <div class="panel" id="camPanel">
        <div class="panel-head"><h3>Cambios que hacen los colegios</h3><button class="btn-ghost" style="width:auto;" id="camRecargar">Actualizar</button></div>
        <p style="margin:0 0 12px;color:var(--silver-dim);font-size:.9rem;">Las personas con acceso cambian desde su panel el color, el escudo y la firma de su membrete. Se aplica al momento; si algo no te convence, pulsa «Deshacer».</p>
        <div id="camLista"><p style="color:var(--silver-dim)">Cargando…</p></div>
      </div>
<!-- /admin_orden: solicitudes -->
'''
t = re.sub(r'<!-- admin_orden: solicitudes -->.*?<!-- /admin_orden: solicitudes -->\n', '', t, flags=re.S)
m = re.search(r'(<div class="page" id="page-colegios">\s*<div class="page-head">.*?</div>\n)', t, re.S)
if m: t = t[:m.end()] + PANEL + t[m.end():]
else: print('AVISO: no encuentro la sección de colegios')

SCRIPT = r'''<!-- admin_orden: script -->
<style>
#solLista .sol{border:1px solid var(--line,rgba(202,205,204,.15));border-radius:12px;padding:14px 16px;margin-bottom:10px}
#solLista .sol.atendida,#solLista .sol.descartada{opacity:.62}
#solLista .sol h4{margin:0 0 4px;font-size:1rem}#solLista .meta{color:var(--silver-dim);font-size:.82rem}
#solLista .contacto{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}#solLista .contacto a,#solLista .acc button{font-size:.82rem;padding:6px 12px;border-radius:999px;border:1px solid var(--line,rgba(202,205,204,.25));color:inherit;text-decoration:none;background:none;cursor:pointer}
#solLista .acc{display:flex;flex-wrap:wrap;gap:8px}#solLista details{margin-top:8px;font-size:.88rem}#solLista summary{cursor:pointer;color:var(--silver-dim)}
#azPanel tr.az-mas{display:none}#azPanel table.az-abierta tr.az-mas{display:table-row}
#azPanel .az-ver{margin-top:8px;font-size:.8rem;padding:5px 12px;border-radius:999px;border:1px solid var(--lin,rgba(202,205,204,.25));background:none;color:var(--oro2,#DDD1B9);cursor:pointer}
#azPanel details.az-sub{margin-top:14px;border-top:1px solid var(--lin,rgba(202,205,204,.13));padding-top:10px}#azPanel details.az-sub>summary{cursor:pointer;font:500 1rem "Bodoni Moda",serif;color:var(--txt,#F5F3EE)}
#azIndice{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 18px;position:sticky;top:0;z-index:2;padding:8px 0;background:var(--bg,#141C19)}#azIndice a{font-size:.78rem;padding:4px 10px;border-radius:999px;border:1px solid var(--lin,rgba(202,205,204,.2));text-decoration:none}
#aiErrBody tr.az-oculto{display:none}#aiErrBody .az-lec{margin-top:6px;font-size:.78rem;line-height:1.45;color:var(--silver-dim)}#aiErrBody .az-lec b{color:var(--gold-light,#DDD1B9);font-weight:500}
.az-err-pie{margin:10px 0 0;font-size:.8rem;color:var(--silver-dim)}.az-err-pie button{margin-left:8px;font-size:.78rem;padding:3px 10px;border-radius:999px;border:1px solid var(--line,rgba(202,205,204,.25));background:none;color:inherit;cursor:pointer}
.az-tag{display:inline-block;font-size:.68rem;padding:1px 8px;border-radius:999px;margin-left:6px;border:1px solid currentColor}
</style>
<script>
/* admin_orden (06/12/2026): solicitudes de colegios con contacto, «Resultados» más corto y errores explicados */
(function(){
  var $ = function(i){ return document.getElementById(i); };
  var E = function(x){ return String(x == null ? '' : x).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); };
  var aviso = function(m, t){ if(typeof showToast === 'function') showToast(m, t); };
  async function token(){ var sb = window.__aurzaneSb; return sb ? ((await sb.auth.getSession()).data.session || {}).access_token || '' : ''; }

  /* ---------- 1. Solicitudes de colegios ---------- */
  var SOL = [];
  async function api(datos){
    var r = await fetch('/colegios/solicitudes.php', { method:'POST', cache:'no-store', headers:{ Authorization:'Bearer ' + await token(), 'Content-Type':'application/json' }, body: JSON.stringify(datos || {}) });
    var j = await r.json().catch(function(){ return {}; });
    if(!r.ok) throw new Error(j.error || 'No se pudo completar.');
    return j;
  }
  function wa(tel){ var d = String(tel || '').replace(/[^\d]/g, ''); return d.length >= 8 ? d : ''; }
  function tarjeta(x){
    var est = x.estado || 'nueva', w = wa(x.telefono);
    var asunto = encodeURIComponent('AURZANE OVP para ' + (x.colegio || 'tu colegio'));
    var cuerpo = encodeURIComponent('Hola, ' + (x.nombre || '') + ':\n\nGracias por tu interés en AURZANE OVP para ' + (x.colegio || 'tu colegio') + '. ');
    var saludo = encodeURIComponent('Hola, ' + (x.nombre || '') + '. Soy Adrián, de AURZANE OVP. Te escribo por la solicitud de ' + (x.colegio || 'tu colegio') + '.');
    return '<div class="sol ' + E(est) + '"><h4>' + E(x.colegio) + (x.tipo === 'militar' ? '<span class="az-tag">Militar</span>' : '') +
      (est !== 'nueva' ? '<span class="az-tag">' + (est === 'atendida' ? 'Atendida' : 'Descartada') + '</span>' : '<span class="az-tag" style="color:var(--gold-light)">Nueva</span>') + '</h4>' +
      '<div class="meta">' + E(x.ciudad) + ' · ' + E(x.nombre) + (x.cargo ? ', ' + E(x.cargo) : '') + (x.estudiantes ? ' · unos ' + E(x.estudiantes) + ' estudiantes' : '') + (x.paquete ? ' · le interesa ' + E(x.paquete) : '') + ' · ' + E((x.fecha || '').slice(0, 10)) + '</div>' +
      '<div class="contacto">' + (x.correo ? '<a href="mailto:' + E(x.correo) + '?subject=' + asunto + '&body=' + cuerpo + '">✉ ' + E(x.correo) + '</a>' : '<span class="meta">Sin correo</span>') +
      (x.telefono ? '<a href="tel:' + E(String(x.telefono).replace(/[^\d+]/g, '')) + '">☎ ' + E(x.telefono) + '</a>' : '') +
      (w ? '<a href="https://wa.me/' + w + '?text=' + saludo + '" target="_blank" rel="noopener">WhatsApp</a>' : '') +
      (x.correo ? '<a href="#" data-sol-copiar="' + E(x.correo) + '">Copiar correo</a>' : '') + '</div>' +
      (x.mensaje ? '<details><summary>Lo que nos pidió</summary><p style="margin:6px 0 0;white-space:pre-wrap">' + E(x.mensaje) + '</p></details>' : '') +
      '<div class="acc" style="margin-top:10px"><button data-sol-crear="' + x.n + '">Crear su colegio con estos datos</button>' +
      (est === 'nueva' ? '<button data-sol-est="' + x.n + '" data-e="atendida">Marcar como atendida</button><button data-sol-est="' + x.n + '" data-e="descartada">Descartar</button>' : '<button data-sol-est="' + x.n + '" data-e="nueva">Volver a pendiente</button>') + '</div></div>';
  }
  function pintarSol(){
    var box = $('solLista'); if(!box) return;
    var nuevas = SOL.filter(function(x){ return (x.estado || 'nueva') === 'nueva'; }), resto = SOL.filter(function(x){ return (x.estado || 'nueva') !== 'nueva'; });
    box.innerHTML = SOL.length ? (nuevas.map(tarjeta).join('') || '<p style="color:var(--silver-dim)">No hay solicitudes pendientes.</p>') +
      (resto.length ? '<details style="margin-top:10px"><summary>Atendidas y descartadas (' + resto.length + ')</summary>' + resto.map(tarjeta).join('') + '</details>' : '')
      : '<p style="color:var(--silver-dim)">Todavía no ha llegado ninguna solicitud.</p>';
    var n = nuevas.length, pill = $('solN'); if(pill){ pill.textContent = n; pill.style.display = n ? '' : 'none'; }
    var nav = document.querySelector('.nav-item[data-page="colegios"] .nav-label');
    if(nav){ var b = nav.querySelector('.az-sol-b'); if(!b){ b = document.createElement('span'); b.className = 'status-pill pending az-sol-b'; b.style.marginLeft = '4px'; nav.appendChild(b); } b.textContent = n; b.style.display = n ? '' : 'none'; }
  }
  async function cargarSol(){ try { SOL = (await api()).solicitudes || []; pintarSol(); } catch(e){ var b = $('solLista'); if(b) b.innerHTML = '<p style="color:var(--silver-dim)">' + E(e.message) + '</p>'; } }
  document.addEventListener('click', async function(ev){
    var c = ev.target.closest('[data-sol-copiar]'); if(c){ ev.preventDefault(); try { await navigator.clipboard.writeText(c.dataset.solCopiar); aviso('Correo copiado', 'success'); } catch(e){} return; }
    var s = ev.target.closest('[data-sol-est]');
    if(s){ s.disabled = true; try { SOL = (await api({ accion:'estado', n: +s.dataset.solEst, estado: s.dataset.e })).solicitudes || []; pintarSol(); aviso('Solicitud actualizada', 'success'); } catch(e){ s.disabled = false; aviso(e.message, 'error'); } return; }
    var k = ev.target.closest('[data-sol-crear]');
    if(k){
      var x = SOL.find(function(y){ return y.n === +k.dataset.solCrear; }); if(!x) return;
      var nb = $('cgNuevoBtn'); if(nb) nb.click();
      setTimeout(function(){
        var put = function(id, v){ var el = $(id); if(el && v != null){ el.value = v; el.dispatchEvent(new Event('input', { bubbles:true })); } };
        put('cgNom', x.colegio); put('cgIns', x.ciudad); put('cgEnf', x.tipo === 'militar' ? 'militar' : 'general');
        var sig = String(x.colegio || '').split(/\s+/).filter(function(w){ return w.length > 3; }).slice(0, 3).join('-');
        put('cgCod', (sig + '-' + new Date().getFullYear()).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9-]/g, ''));
        try { sessionStorage.setItem('azAccesoPendiente', JSON.stringify({ correo: x.correo, nombre: x.nombre, rol: /rector|director/i.test(x.cargo || '') ? 'direccion' : 'orientador' })); } catch(e){}
        var p = $('cgFormPanel'); if(p) p.scrollIntoView({ behavior:'smooth', block:'start' });
        aviso('Revisa los datos y pulsa «Guardar colegio». Después, en «Accesos», su correo ya estará escrito.', 'info');
      }, 250);
    }
  });
  // al abrir «Accesos» de un colegio, se rellena el correo de la última solicitud usada
  var eq = $('cgEqPanel');
  if(eq) new MutationObserver(function(){
    if(eq.style.display === 'none') return;
    var p; try { p = JSON.parse(sessionStorage.getItem('azAccesoPendiente') || 'null'); } catch(e){}
    if(!p || !$('cgEqMail') || $('cgEqMail').value) return;
    $('cgEqMail').value = p.correo || ''; if($('cgEqNom')) $('cgEqNom').value = p.nombre || ''; if($('cgEqRol')) $('cgEqRol').value = p.rol;
    sessionStorage.removeItem('azAccesoPendiente');
  }).observe(eq, { attributes:true, attributeFilter:['style'] });
  if($('solRecargar')) $('solRecargar').onclick = cargarSol;
  setTimeout(function(){ if(window.__aurzaneSb) cargarSol(); }, 2500);
  document.addEventListener('click', function(ev){ var n = ev.target.closest('.nav-item[data-page="colegios"]'); if(n) setTimeout(cargarSol, 300); });

  /* ---------- 2. Resultados: 8 filas por tabla, secciones secundarias plegadas e índice ---------- */
  var LIM = 6;
  function ordenarPanel(app){
    if(!app || !app.querySelector('h2') || app.dataset.azOrden === '1') return;
    app.dataset.azOrden = '1';
    app.querySelectorAll('table').forEach(function(tb){
      var filas = [].slice.call(tb.querySelectorAll('tr')).filter(function(r){ return !r.querySelector('th'); });
      if(filas.length <= LIM + 2) return;
      filas.slice(LIM).forEach(function(r){ r.classList.add('az-mas'); });
      var b = document.createElement('button'); b.type = 'button'; b.className = 'az-ver'; b.dataset.n = filas.length - LIM;
      b.textContent = 'Ver todo (' + (filas.length - LIM) + ' más)';
      tb.parentNode.insertBefore(b, tb.nextSibling);
    });
    // dentro de una caja, cada h2 que no es el primero abre una subsección plegada
    app.querySelectorAll('.caja').forEach(function(caja){
      var hs = [].slice.call(caja.children).filter(function(e){ return e.tagName === 'H2'; });
      hs.slice(1).forEach(function(h){
        var d = document.createElement('details'); d.className = 'az-sub'; var sm = document.createElement('summary'); sm.textContent = h.textContent; d.appendChild(sm);
        var sig = h.nextSibling; caja.insertBefore(d, h); h.remove();
        while(sig && !(sig.tagName === 'H2')){ var nx = sig.nextSibling; d.appendChild(sig); sig = nx; }
      });
    });
    var cajas = [].slice.call(app.querySelectorAll('.caja')).filter(function(c){ return c.querySelector('h2'); });
    cajas.forEach(function(c, i){ c.id = 'azSec' + i; });
    var ind = document.createElement('nav'); ind.id = 'azIndice'; ind.setAttribute('aria-label', 'Ir a una sección');
    ind.innerHTML = cajas.map(function(c, i){ return '<a href="#azSec' + i + '">' + E(c.querySelector('h2').textContent) + '</a>'; }).join('');
    var kp = app.querySelector('.kpis'); if(kp) kp.parentNode.insertBefore(ind, kp.nextSibling); else app.insertBefore(ind, app.firstChild);
    // solicitudes de colegios: enlace a la ficha con el contacto
    cajas.forEach(function(c){ if(/Solicitudes de colegios/.test(c.querySelector('h2').textContent)){ var a = document.createElement('p'); a.style.marginTop = '10px'; a.innerHTML = '<a href="#colegios" data-az-ir="colegios">Ver sus datos de contacto y responder →</a>'; c.appendChild(a); } });
  }
  var app = $('azPanel');
  if(app){
    new MutationObserver(function(){ if(app.querySelector('#azIndice')) return; app.dataset.azOrden = ''; setTimeout(function(){ ordenarPanel(app); }, 50); }).observe(app, { childList:true });
    app.addEventListener('click', function(ev){
      var b = ev.target.closest('.az-ver');
      if(b){ var tb = b.previousElementSibling; var ab = tb.classList.toggle('az-abierta'); b.textContent = ab ? 'Mostrar menos' : 'Ver todo (' + b.dataset.n + ' más)'; if(!ab) tb.scrollIntoView({ block:'nearest' }); return; }
      var a = ev.target.closest('#azIndice a');
      if(a){ ev.preventDefault(); var d = document.querySelector(a.getAttribute('href')); if(d) d.scrollIntoView({ behavior:'smooth', block:'start' }); return; }
      var ir = ev.target.closest('[data-az-ir]'); if(ir){ ev.preventDefault(); var n = document.querySelector('.nav-item[data-page="' + ir.dataset.azIr + '"]'); if(n) n.click(); }
    });
  }

  /* ---------- 3. Errores: explicación, arreglo y ocultar ruido y antiguos ---------- */
  var INF = null, VER_TODO = false;
  async function informe(){
    if(INF) return INF;
    try { var j = await (await fetch('/ai/api.php', { cache:'no-store', headers:{ Authorization:'Bearer ' + await token() } })).json(); INF = ((j.informe || {}).errores) || {}; } catch(e){ INF = {}; }
    return INF;
  }
  async function explicarErrores(){
    var body = $('aiErrBody'); if(!body || body.dataset.azErr === '1') return;
    body.dataset.azErr = '1';
    var er = await informe(), lec = (er.lecciones || []).map(function(l){ try { return [new RegExp(l[0], 'i'), l[1], l[2]]; } catch(e){ return null; } }).filter(Boolean);
    var ruido; try { ruido = new RegExp(er.ruido || 'ethereum|onSystemThemeChanged', 'i'); } catch(e){ ruido = /ethereum|onSystemThemeChanged/i; }
    var cor = (er.corregidos || []).map(function(c){ return c.mensaje; });
    var limite = new Date(Date.now() - 14 * 864e5).toISOString().slice(0, 10), nRuido = 0, nViejo = 0;
    [].slice.call(body.rows).forEach(function(tr){
      if(tr.cells.length < 4) return;
      var msg = tr.cells[1].innerText, fecha = tr.cells[3].innerText.trim().slice(0, 10);
      var esRuido = ruido.test(msg), viejo = fecha && fecha < limite;
      if(esRuido){ nRuido++; } else if(viejo){ nViejo++; }
      tr.classList.toggle('az-oculto', !VER_TODO && (esRuido || viejo));
      if(!tr.querySelector('.az-lec')){
        var l = lec.find(function(x){ return x[0].test(msg); }), d = document.createElement('div'); d.className = 'az-lec';
        var hecho = cor.some(function(m){ return msg.indexOf(m.slice(0, 60)) >= 0; });
        d.innerHTML = (hecho ? '<span class="az-tag" style="color:var(--ai-ok,#8CC084)">Corregido</span> ' : '') + (esRuido ? '<span class="az-tag">No es de AURZANE</span> ' : '') + (viejo && !esRuido ? '<span class="az-tag">Sin repetirse en 14 días</span> ' : '') +
          (l ? '<b>Qué es:</b> ' + E(l[1]) + '<br><b>Cómo se arregla:</b> ' + E(l[2]) : (esRuido || viejo ? '' : '<b>Sin lección todavía:</b> si se repite, la IA lo diagnostica sola en «Reparaciones».'));
        tr.cells[1].appendChild(d);
      }
    });
    var pie = $('azErrPie'); if(!pie){ pie = document.createElement('p'); pie.id = 'azErrPie'; pie.className = 'az-err-pie'; body.closest('.ai-card').appendChild(pie); }
    pie.innerHTML = (nViejo || nRuido) ? (VER_TODO ? 'Se ven todos.' : 'Ocultos: ' + nViejo + ' sin repetirse en 14 días y ' + nRuido + ' de extensiones del navegador.') + '<button type="button" id="azErrTodo">' + (VER_TODO ? 'Ocultar de nuevo' : 'Ver todos') + '</button>' : '';
    var v = $('aiErrVacio'); if(v && !VER_TODO) v.hidden = [].slice.call(body.rows).some(function(r){ return !r.classList.contains('az-oculto'); });
    if(v && !v.hidden) v.textContent = 'Ningún error nuevo en las últimas dos semanas.';
  }
  document.addEventListener('click', function(ev){ if(ev.target.id === 'azErrTodo'){ VER_TODO = !VER_TODO; var b = $('aiErrBody'); if(b){ b.dataset.azErr = ''; explicarErrores(); } } });
  var eb = $('aiErrBody');
  if(eb) new MutationObserver(function(){ eb.dataset.azErr = ''; setTimeout(explicarErrores, 30); }).observe(eb, { childList:true });
  /* ---------- 4. Imágenes desde archivo (06/12/2026): escudo de colegio, logo de universidad y portada de artículo ---------- */
  async function aImagen(file, max, tipo){
    var url = URL.createObjectURL(file);
    try {
      var img = new Image(); img.src = url; await img.decode();
      var w0 = img.naturalWidth || max, h0 = img.naturalHeight || max, k = Math.min(1, max / Math.max(w0, h0));
      var c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w0 * k)); c.height = Math.max(1, Math.round(h0 * k));
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      return await new Promise(function(ok, mal){ c.toBlob(function(b){ b ? ok(b) : mal(new Error('No se pudo leer la imagen')); }, tipo, .88); });
    } finally { URL.revokeObjectURL(url); }
  }
  var SUBIDAS = { cgEsc:['colegio', 600, 'image/png'], uLogoUrl:['logo', 600, 'image/png'], artImagen:['portada', 1600, 'image/webp'] };
  Object.keys(SUBIDAS).forEach(function(id){
    var inp = $(id); if(!inp || inp.dataset.azSubir) return; inp.dataset.azSubir = '1';
    var cfg = SUBIDAS[id], caja = document.createElement('div'); caja.style.cssText = 'display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:8px';
    caja.innerHTML = '<label class="btn-ghost" style="width:auto;cursor:pointer;margin:0">Subir imagen desde el ordenador<input type="file" accept="image/png,image/jpeg,image/webp,image/gif,image/svg+xml,image/avif,image/bmp" style="display:none"></label>' +
      '<img alt="" style="display:none;max-height:56px;max-width:140px;border-radius:6px;background:#fff;padding:2px"><span style="font-size:.78rem;color:var(--silver-dim)">PNG, JPG, WebP, GIF, SVG o AVIF. Se optimiza sola.</span>';
    inp.parentNode.appendChild(caja);
    var prev = caja.querySelector('img'), fi = caja.querySelector('input');
    var verPrev = function(){ var v = inp.value.trim(); if(/^https:\/\//.test(v)){ prev.src = v; prev.style.display = ''; } else prev.style.display = 'none'; };
    inp.addEventListener('input', verPrev); inp.addEventListener('change', verPrev); setInterval(function(){ if(prev.dataset.v !== inp.value){ prev.dataset.v = inp.value; verPrev(); } }, 800);
    fi.addEventListener('change', async function(){
      var f = fi.files && fi.files[0]; if(!f) return;
      if(f.size > 15 * 1048576){ aviso('La imagen pesa más de 15 MB. Usa una más pequeña.', 'error'); return; }
      try {
        aviso('Subiendo imagen…', 'info');
        var blob = await aImagen(f, cfg[1], cfg[2]);
        if(blob.size > 2 * 1048576) throw new Error('Incluso optimizada pesa más de 2 MB.');
        var ext = cfg[2] === 'image/webp' ? '.webp' : '.png', ruta = cfg[0] + '-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8) + ext;
        var sb = window.__aurzaneSb, up = await sb.storage.from('escudos').upload(ruta, blob, { contentType: cfg[2], cacheControl: '31536000', upsert: false });
        if(up.error) throw new Error(up.error.message);
        inp.value = sb.storage.from('escudos').getPublicUrl(ruta).data.publicUrl; inp.dispatchEvent(new Event('input', { bubbles:true })); verPrev();
        aviso('Imagen subida. Pulsa «Guardar» para quedarte con ella.', 'success');
      } catch(e){ aviso('No se pudo subir la imagen: ' + e.message, 'error'); }
      fi.value = '';
    });
  });
  // una dirección que solo existe en tu ordenador (file:///C:/…) o sin https no se puede guardar: nadie más la vería
  document.addEventListener('click', function(ev){
    var g = ev.target.closest('#cgGuardar'); if(!g) return;
    var v = ($('cgEsc') || {}).value || '';
    if(v.trim() && !/^https:\/\//i.test(v.trim())){
      ev.stopImmediatePropagation(); ev.preventDefault();
      aviso(/^file:|^[a-z]:\\/i.test(v.trim()) ? 'Ese escudo está solo en tu ordenador. Pulsa «Subir imagen desde el ordenador» y elige el archivo.' : 'La dirección del escudo tiene que empezar por https://. O súbelo desde el ordenador.', 'error');
    }
  }, true);

  /* ---------- 5. Dar de baja, reactivar o eliminar un colegio ---------- */
  async function colegio(id){ var q = await window.__aurzaneSb.rpc('colegio_mis_colegios'); return (q.data || []).filter(function(c){ return c.id === id; })[0]; }
  async function guardarActivo(c, activo){
    return window.__aurzaneSb.rpc('colegio_guardar', { p_id: c.id, p_nombre: c.nombre, p_subtitulo: c.subtitulo || '', p_institucion: c.institucion || '', p_codigo: c.codigo,
      p_enfoque: c.enfoque || 'general', p_color: c.color_acento || '', p_escudo: /^https:\/\//.test(c.escudo_url || '') ? c.escudo_url : '', p_activo: activo });
  }
  function botonesColegios(){
    var tb = $('cgTabla'); if(!tb) return;
    [].slice.call(tb.querySelectorAll('[data-cg-edit]')).forEach(function(ed){
      var td = ed.parentNode; if(td.querySelector('[data-cg-baja]')) return;
      var inactivo = /Inactivo/.test(td.parentNode.cells[0].innerText);
      td.insertAdjacentHTML('beforeend', ' <button class="btn-mini" data-cg-baja="' + ed.dataset.cgEdit + '" data-act="' + (inactivo ? '1' : '0') + '">' + (inactivo ? 'Reactivar' : 'Dar de baja') + '</button> <button class="btn-mini" data-cg-borrar="' + ed.dataset.cgEdit + '" style="color:var(--ai-bad,#E39B9B)">Eliminar</button>');
    });
  }
  var cgT = $('cgTabla'); if(cgT){ new MutationObserver(botonesColegios).observe(cgT, { childList:true }); botonesColegios(); }
  document.addEventListener('click', async function(ev){
    var b = ev.target.closest('[data-cg-baja],[data-cg-borrar]'); if(!b) return;
    var id = b.dataset.cgBaja || b.dataset.cgBorrar, sb = window.__aurzaneSb;
    if(b.dataset.ok !== '1'){
      var txt = b.textContent; b.dataset.ok = '1';
      b.textContent = b.dataset.cgBorrar ? '¿Eliminar del todo? Pulsa otra vez' : (b.dataset.act === '1' ? '¿Reactivar? Pulsa otra vez' : '¿Dar de baja? Pulsa otra vez');
      setTimeout(function(){ b.dataset.ok = ''; b.textContent = txt; }, 5000); return;
    }
    b.disabled = true;
    try {
      var c = await colegio(id); if(!c) throw new Error('No encuentro el colegio.');
      var acc = await sb.from('colegio_miembros').select('email,nombre,rol').eq('membrete_id', id);
      if(b.dataset.cgBaja){
        var reactivar = b.dataset.act === '1', r = await guardarActivo(c, reactivar);
        if(r.error) throw new Error(r.error.message);
        if(!reactivar){ var q = await sb.from('colegio_miembros').delete().eq('membrete_id', id); if(q.error) throw new Error(q.error.message); }
        aviso(reactivar ? 'Colegio reactivado. Vuelve a darle acceso a su equipo en «Accesos».' : 'Colegio dado de baja: su enlace deja de funcionar y nadie del colegio puede entrar. Sus estudiantes conservan sus informes.', 'success');
      } else {
        var est = await sb.rpc('colegio_estudiantes', { p_membrete: id });
        if(est.error) throw new Error('No pude comprobar sus estudiantes: ' + est.error.message);
        var n = (est.data || []).length;
        if(n){ aviso('Tiene ' + n + (n === 1 ? ' estudiante' : ' estudiantes') + ' con informes. Para no perderlos, usa «Dar de baja» en vez de eliminar.', 'error'); b.disabled = false; b.dataset.ok = ''; b.textContent = 'Eliminar'; return; }
        await api({ accion:'archivar_colegio', colegio: c, accesos: acc.data || [] });   // copia en el servidor antes de borrar
        // 06/12/2026: colegio_eliminar (ovp-panel/colegios6.sql) desvincula a los estudiantes ya eliminados, que antes bloqueaban el borrado
        var d = await sb.rpc('colegio_eliminar', { p_membrete: id });
        if(d.error) throw new Error(d.error.message);
        aviso('Colegio eliminado. Queda una copia de sus datos en el servidor (privado-colegios/colegios-eliminados.json).', 'success');
      }
      if(window.__cgCargar) window.__cgCargar();
    } catch(e){ aviso('No se pudo completar: ' + e.message, 'error'); b.disabled = false; }
  });
  /* ---------- 6. Cambios de membrete hechos por los colegios, con «Deshacer» ---------- */
  function difCambio(c){
    var n = { color_banda:'color', escudo_url:'escudo', firma_nombre:'nombre de la firma', firma_cargo:'cargo', firma_registro:'registro', firma_url:'imagen de la firma' };
    return Object.keys(n).filter(function(k){ return (c.antes || {})[k] !== (c.despues || {})[k]; }).map(function(k){ return n[k]; }).join(', ') || 'sin cambios visibles';
  }
  async function cargarCambios(){
    var box = $('camLista'), sb = window.__aurzaneSb; if(!box || !sb) return;
    var r = await sb.from('membrete_cambios').select('id,membrete_id,email,antes,despues,deshecho,creado').order('creado', { ascending:false }).limit(30);
    if(r.error){ box.innerHTML = '<p style="color:var(--silver-dim)">' + E(r.error.message) + '</p>'; return; }
    var q = await sb.rpc('colegio_mis_colegios'), nom = {}; (q.data || []).forEach(function(c){ nom[c.id] = c.nombre + (c.subtitulo ? ' ' + c.subtitulo : ''); });
    var l = r.data || [];
    box.innerHTML = l.length ? '<div class="table-scroll"><table><thead><tr><th>Fecha</th><th>Colegio</th><th>Quién</th><th>Qué cambió</th><th></th></tr></thead><tbody>' + l.map(function(c){
      var d = c.despues || {};
      return '<tr' + (c.deshecho ? ' style="opacity:.55"' : '') + '><td class="mono" style="font-size:.78rem">' + E(String(c.creado).slice(0, 16).replace('T', ' ')) + '</td><td>' + E(nom[c.membrete_id] || '—') + '</td><td style="font-size:.85rem">' + E(c.email || '') + '</td><td style="font-size:.85rem">' +
        (d.color_banda ? '<span style="display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:middle;margin-right:6px;background:' + E(d.color_banda) + '"></span>' : '') + E(difCambio(c)) +
        (d.escudo_url ? ' <img src="' + E(d.escudo_url) + '" alt="" style="height:22px;vertical-align:middle;background:#fff;border-radius:4px">' : '') + '</td><td>' +
        (c.deshecho ? 'Deshecho' : '<button class="btn-mini" data-cam-deshacer="' + c.id + '">Deshacer</button>') + '</td></tr>';
    }).join('') + '</tbody></table></div>' : '<p style="color:var(--silver-dim)">Ningún colegio ha cambiado su membrete todavía.</p>';
  }
  document.addEventListener('click', async function(ev){
    var b = ev.target.closest('[data-cam-deshacer]'); if(!b) return;
    if(b.dataset.ok !== '1'){ b.dataset.ok = '1'; b.textContent = '¿Deshacer? Pulsa otra vez'; setTimeout(function(){ b.dataset.ok = ''; b.textContent = 'Deshacer'; }, 4000); return; }
    b.disabled = true; var r = await window.__aurzaneSb.rpc('colegio_deshacer_cambio', { p_cambio: +b.dataset.camDeshacer });
    aviso(r.error ? 'No se pudo deshacer: ' + r.error.message : 'Cambio deshecho: el membrete vuelve a como estaba.', r.error ? 'error' : 'success'); cargarCambios();
  });
  if($('camRecargar')) $('camRecargar').onclick = cargarCambios;
  setTimeout(function(){ if(window.__aurzaneSb) cargarCambios(); }, 3000);
  document.addEventListener('click', function(ev){ if(ev.target.closest('.nav-item[data-page="colegios"]')) setTimeout(cargarCambios, 400); });
  /* ---------- 7. Correo de bienvenida al dar acceso (06/12/2026) ---------- */
  async function bienvenida(correo, colegioId, nombre, reenviar){
    var q = await window.__aurzaneSb.rpc('colegio_mis_colegios'), c = (q.data || []).filter(function(x){ return x.id === colegioId; })[0];
    if(!c) throw new Error('No encuentro el colegio.');
    var tk = await window.__aurzaneSb.rpc('colegio_token', { p_membrete: colegioId, p_email: correo });   // enlace personal de activación
    var r = await api({ accion:'bienvenida', correo: correo, codigo: c.codigo, activar: (tk && tk.data) || '', colegio: c.nombre + (c.subtitulo ? ' ' + c.subtitulo : ''), nombre: nombre || '', reenviar: !!reenviar });
    // si venía de una solicitud con ese correo, queda atendida
    var sol = SOL.filter(function(x){ return (x.correo || '').toLowerCase() === correo && (x.estado || 'nueva') === 'nueva'; })[0];
    if(sol){ try { SOL = (await api({ accion:'estado', n: sol.n, estado:'atendida' })).solicitudes || SOL; pintarSol(); } catch(e){} }
    return r;
  }
  var tituloEq = function(){ return ($('cgEqTitulo') || {}).textContent || ''; };
  document.addEventListener('click', function(ev){
    if(!ev.target.closest('#cgEqDar')) return;
    var correo = (($('cgEqMail') || {}).value || '').trim().toLowerCase(), nombre = (($('cgEqNom') || {}).value || '').trim();
    if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(correo)) return;
    setTimeout(async function(){
      var m = await window.__aurzaneSb.from('colegio_miembros').select('membrete_id').eq('email', correo);
      var q = await window.__aurzaneSb.rpc('colegio_mis_colegios');
      var ids = (m.data || []).map(function(x){ return x.membrete_id; });
      var c = (q.data || []).filter(function(x){ return ids.indexOf(x.id) >= 0 && tituloEq().indexOf(x.nombre) >= 0; })[0];
      if(!c) return;
      try { var r = await bienvenida(correo, c.id, nombre); aviso(r.ya ? 'Ese correo ya recibió la bienvenida el ' + r.ya + '.' : (r.ok ? 'Le he enviado un correo de bienvenida con los pasos a ' + correo + '.' : 'El acceso está dado, pero el correo no salió. Reinténtalo con «Reenviar bienvenida».'), r.ok || r.ya ? 'success' : 'error'); }
      catch(e){ aviso('El acceso está dado, pero no se pudo enviar el correo: ' + e.message, 'error'); }
    }, 2500);
  }, true);
  // botón «Reenviar bienvenida» en cada persona con acceso
  var eqT = $('cgEqTabla');
  if(eqT) new MutationObserver(function(){
    [].slice.call(eqT.querySelectorAll('[data-cg-quitar]')).forEach(function(q){
      if(q.parentNode.querySelector('[data-cg-bienv]')) return;
      q.insertAdjacentHTML('beforebegin', '<button class="btn-mini" data-cg-bienv="' + E(q.getAttribute('data-cg-quitar')) + '">Reenviar bienvenida</button> ');
    });
    estadoAccesos();
  }).observe(eqT, { childList:true });
  // 07/12/2026: cada acceso se activa con el enlace personal del correo (colegios8.sql); aquí se ve si ya lo activó
  var estT = 0;
  function estadoAccesos(){
    clearTimeout(estT); estT = setTimeout(async function(){
      try {
        var sb = window.__aurzaneSb, q = await sb.rpc('colegio_mis_colegios'), c = (q.data || []).filter(function(x){ return tituloEq().indexOf(x.nombre) >= 0; })[0];
        if(!c) return;
        var m = await sb.from('colegio_miembros').select('email,activado_at').eq('membrete_id', c.id); if(m.error) return;
        var act = {}; (m.data || []).forEach(function(r){ act[r.email] = r.activado_at; });
        [].slice.call(eqT.querySelectorAll('[data-cg-bienv]')).forEach(function(b){
          var em = b.dataset.cgBienv, sp = b.parentNode.querySelector('.cg-act');
          if(!sp){ b.insertAdjacentHTML('beforebegin', '<span class="cg-act" style="font-size:.78rem;margin-right:8px"></span>'); sp = b.parentNode.querySelector('.cg-act'); }
          sp.textContent = act[em] ? '✓ Activado' : 'Pendiente de activar';
          sp.style.color = act[em] ? '#2E7D32' : '#B26A00';
          sp.title = act[em] ? 'Activó su acceso el ' + new Date(act[em]).toLocaleDateString('es-ES') : 'Aún no abrió su enlace personal. Usa «Reenviar bienvenida» si no le llegó.';
        });
      } catch(e){}
    }, 400);
  }
  document.addEventListener('click', async function(ev){
    var b = ev.target.closest('[data-cg-bienv]'); if(!b) return;
    var q = await window.__aurzaneSb.rpc('colegio_mis_colegios'), c = (q.data || []).filter(function(x){ return tituloEq().indexOf(x.nombre) >= 0; })[0];
    if(!c){ aviso('No encuentro el colegio de este acceso.', 'error'); return; }
    b.disabled = true;
    try { var r = await bienvenida(b.dataset.cgBienv, c.id, '', true); aviso(r.ok ? 'Correo de bienvenida enviado a ' + b.dataset.cgBienv + '.' : 'El correo no salió. Inténtalo más tarde.', r.ok ? 'success' : 'error'); }
    catch(e){ aviso('No se pudo enviar: ' + e.message, 'error'); }
    b.disabled = false;
  });
  /* ---------- 8. «Eliminar» en Membretes: los estudiantes ya eliminados también bloqueaban el borrado ---------- */
  document.addEventListener('click', function(ev){
    var b = ev.target.closest('[data-delete-membrete]'); if(!b || !window.__aurzaneSb) return;
    window.__aurzaneSb.from('clientes').update({ membrete_id: null }).eq('membrete_id', b.dataset.deleteMembrete).not('eliminado_at', 'is', null).then(function(){}, function(){});
  }, true);
})();
</script>
<!-- /admin_orden: script -->
'''
t = re.sub(r'<!-- admin_orden: script -->.*?<!-- /admin_orden: script -->\n', '', t, flags=re.S)
i = t.rfind('</body>')
t = t[:i] + SCRIPT + t[i:]
if guardar(f, t): print('admin.html actualizado')
else: print('admin.html sin cambios')

# ---------------------------------------------------------------- 4. arreglos de errores de visitantes
lj = os.path.join(pub, 'biblioteca', 'leer.js')
if os.path.exists(lj):
    s = open(lj, encoding='utf-8').read()
    n = s.replace('pdfjs-dist@4.2.67/build/', 'pdfjs-dist@4.2.67/legacy/build/')
    if guardar(lj, n): print('leer.js: pdf.js legacy para navegadores antiguos')
rh = os.path.join(pub, 'research.html')
if os.path.exists(rh):
    s = open(rh, encoding='utf-8').read()
    n = s.replace("addEventListener('scroll', () => $('arriba').classList.toggle('ver', scrollY > 900), { passive:true });",
                  "addEventListener('scroll', () => { const a_ = $('arriba'); if(a_) a_.classList.toggle('ver', scrollY > 900); }, { passive:true });")
    if guardar(rh, n): print('research.html: botón «arriba» opcional')
