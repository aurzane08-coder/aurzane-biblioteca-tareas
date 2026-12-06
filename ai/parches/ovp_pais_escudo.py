"""OVP (06/12/2026, petición de Adrián):
1. «Dónde estudiar» por país: el estudiante elige el país (por defecto, el de su zona horaria o idioma) y ve dónde se estudian
   sus carreras en ese país, cómo es el acceso (pasos, documentos, calendario y webs oficiales) y las herramientas de NEXUS.
   Datos: los mismos que usa la app Universidades (nexus.aurzane.com/universidades/datos/app/indice.json y acceso.json),
   servidos desde ovp.aurzane.com/paises-estudiar.php (mismo dominio, siempre al día). España conserva la nota sobre 14.
2. Texto de la banda del membrete siempre legible: si el color guardado no contrasta (p. ej. verde sobre verde), se usa
   blanco o casi negro, el que más contraste dé (WCAG 4,5:1). En pantalla, en PDF y en Word.
3. Escudo sin fondo blanco: al exportar el informe se quita el fondo blanco del escudo y sus márgenes vacíos
   (la subida del colegio ya lo hace al subir; ovp-panel/escudos_limpios.py limpia los que ya estaban).
4. imagen-remota.php: el panel del colegio puede usar el enlace de una imagen (escudo o firma) aunque la web no permita
   descargarla desde el navegador. Solo con sesión de AURZANE ID, solo imágenes, máximo 10 MB, sin direcciones internas.
Repetible (marcadores). Copia previa de cada archivo en ovp.aurzane.com/eliminar/ovp-pais-escudo-FECHA/."""
import os, re, sys, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'ovp.aurzane.com', 'public_html')
V = '20261206c'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read() if os.path.exists(ruta) else None
    if viejo == nuevo: return False
    if viejo is not None:
        copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'ovp-pais-escudo-' + hoy, os.path.relpath(ruta, pub))
        if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta, 'w', encoding='utf-8').write(nuevo); return True


def entre(s, ini, fin, nuevo):
    """Sustituye lo que hay entre los marcadores ini/fin (incluidos) o devuelve None si no están."""
    i = s.find(ini); j = s.find(fin, i + 1) if i >= 0 else -1
    if i < 0 or j < 0: return None
    return s[:i] + nuevo + s[j + len(fin):]


# ---------------------------------------------------------------- 1. ayudas comunes en informe-opciones.js
AYUDAS = r'''/* ovp-ayudas-imagen (06/12/2026): texto de banda legible y escudo sin fondo blanco */
(function(g){
  function lin(c){ c /= 255; return c <= .03928 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4); }
  function lum(hex){ var m = /^#?([0-9a-f]{6})$/i.exec(String(hex || '').trim()); if(!m) return null; var n = parseInt(m[1], 16); return .2126 * lin(n >> 16 & 255) + .7152 * lin(n >> 8 & 255) + .0722 * lin(n & 255); }
  function contraste(a, b){ var x = lum(a), y = lum(b); if(x == null || y == null) return 0; return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); }
  g.ovpContraste = contraste;
  // el color guardado vale si se lee bien (4,5:1); si no, blanco o casi negro, el que más contraste
  g.ovpTextoBanda = function(fondo, guardado){
    if(lum(fondo) == null) return guardado || '#192D26';
    if(guardado && contraste(fondo, guardado) >= 4.5) return guardado;
    return contraste(fondo, '#FFFFFF') >= contraste(fondo, '#1A1A1A') ? '#FFFFFF' : '#1A1A1A';
  };
  // quita el fondo blanco o casi blanco que toca los bordes (no el blanco de dentro del escudo) y recorta los márgenes vacíos
  g.ovpLimpiarFondo = function(c){
    try {
      var w = c.width, h = c.height; if(w < 4 || h < 4) return c;
      var x = c.getContext('2d'), d = x.getImageData(0, 0, w, h), p = d.data, n = w * h, i, xx, yy;
      var fondo = new Uint8Array(n);
      for(i = 0; i < n; i++){
        var r = p[i * 4], v = p[i * 4 + 1], b = p[i * 4 + 2], a = p[i * 4 + 3], mn = Math.min(r, v, b), mx = Math.max(r, v, b);
        fondo[i] = a < 16 ? 2 : (mn >= 226 && mx - mn <= 30 ? 1 : 0);
      }
      var borde = 0, claros = 0;
      function mira(k){ borde++; if(fondo[k] === 1) claros++; }
      for(xx = 0; xx < w; xx++){ mira(xx); mira((h - 1) * w + xx); }
      for(yy = 1; yy < h - 1; yy++){ mira(yy * w); mira(yy * w + w - 1); }
      if(claros / borde >= .45){
        var vis = new Uint8Array(n), pila = new Int32Array(n), sp = 0;
        var push = function(k){ if(!vis[k] && fondo[k]){ vis[k] = 1; pila[sp++] = k; } };
        for(xx = 0; xx < w; xx++){ push(xx); push((h - 1) * w + xx); }
        for(yy = 0; yy < h; yy++){ push(yy * w); push(yy * w + w - 1); }
        while(sp){ var k = pila[--sp], kx = k % w; p[k * 4 + 3] = 0; if(kx > 0) push(k - 1); if(kx < w - 1) push(k + 1); if(k >= w) push(k - w); if(k < n - w) push(k + w); }
        for(i = 0; i < n; i++){   // borde suave: los píxeles claros pegados al fondo quitado se vuelven semitransparentes
          if(vis[i]) continue; var ix = i % w;
          if(!((ix > 0 && vis[i - 1]) || (ix < w - 1 && vis[i + 1]) || (i >= w && vis[i - w]) || (i < n - w && vis[i + w]))) continue;
          var m2 = Math.min(p[i * 4], p[i * 4 + 1], p[i * 4 + 2]);
          if(m2 > 170 && Math.max(p[i * 4], p[i * 4 + 1], p[i * 4 + 2]) - m2 < 40) p[i * 4 + 3] = Math.min(p[i * 4 + 3], Math.round(255 * (255 - m2) / 85));
        }
        x.putImageData(d, 0, 0);
      }
      var x0 = w, y0 = h, x1 = -1, y1 = -1;
      for(yy = 0; yy < h; yy++) for(xx = 0; xx < w; xx++) if(p[(yy * w + xx) * 4 + 3] > 12){ if(xx < x0) x0 = xx; if(xx > x1) x1 = xx; if(yy < y0) y0 = yy; if(yy > y1) y1 = yy; }
      if(x1 < 0) return c;
      x0 = Math.max(0, x0 - 2); y0 = Math.max(0, y0 - 2); x1 = Math.min(w - 1, x1 + 2); y1 = Math.min(h - 1, y1 + 2);
      if(x0 === 0 && y0 === 0 && x1 === w - 1 && y1 === h - 1) return c;
      var o = document.createElement('canvas'); o.width = x1 - x0 + 1; o.height = y1 - y0 + 1;
      o.getContext('2d').drawImage(c, x0, y0, o.width, o.height, 0, 0, o.width, o.height);
      return o;
    } catch(e){ return c; }   // imagen de otra web sin permiso para leerla: se deja como está
  };
})(window);
/* /ovp-ayudas-imagen */
'''
f = os.path.join(pub, 'informe-opciones.js'); s = open(f, encoding='utf-8').read()
s2 = entre(s, '/* ovp-ayudas-imagen', '/* /ovp-ayudas-imagen */\n', AYUDAS)
if s2 is None: s2 = s.rstrip('\n') + '\n' + AYUDAS
if guardar(f, s2): print('informe-opciones.js: ayudas de contraste y escudo sin fondo')

# ---------------------------------------------------------------- 2. informe en pantalla: texto de la banda legible
f = os.path.join(pub, 'informe-v2.js'); s = open(f, encoding='utf-8').read()
s2 = re.sub(r"esc\(membrete\.color_texto_banda \|\| '(#[0-9A-Fa-f]{6})'\)",
            r"esc(window.ovpTextoBanda ? window.ovpTextoBanda(membrete.color_banda, membrete.color_texto_banda) : (membrete.color_texto_banda || '\1'))", s)
if 'ovpTextoBanda' not in s2: print('AVISO: no encuentro el color del texto de la banda en informe-v2.js')
if guardar(f, s2): print('informe-v2.js: texto de la banda siempre legible')

# ---------------------------------------------------------------- 3. PDF y Word: mismo contraste y escudo sin fondo
f = os.path.join(pub, 'informe-export.js'); s = open(f, encoding='utf-8').read()
s2 = s.replace("hexARgb(m.color_texto_banda, [20, 33, 61])",
               "hexARgb(global.ovpTextoBanda ? global.ovpTextoBanda(m.color_banda, m.color_texto_banda) : m.color_texto_banda, [20, 33, 61])")
ANT = "      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);\n      var dataUrl = c.toDataURL('image/png');"
if ANT in s2 and 'ovpLimpiarFondo' not in s2:
    s2 = s2.replace(ANT, "      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);\n      if(global.ovpLimpiarFondo) c = global.ovpLimpiarFondo(c);   /* escudo sin fondo blanco */\n      var dataUrl = c.toDataURL('image/png');", 1)
if 'ovpLimpiarFondo' not in s2: print('AVISO: no encuentro el escudo en informe-export.js')
if guardar(f, s2): print('informe-export.js: contraste y escudo sin fondo en PDF y Word')

for h in glob.glob(os.path.join(pub, '*.html')):
    s = open(h, encoding='utf-8').read()
    s2 = re.sub(r'(informe-(?:opciones|v2|export)\.js)\?v=[\w-]+', r'\1?v=' + V, s)
    if guardar(h, s2): print('versiones al día en', os.path.basename(h))

# ---------------------------------------------------------------- 4. imagen desde un enlace (panel del colegio)
PHP_IMG = r'''<?php
// Imagen desde un enlace para el panel del colegio (escudo y firma), 06/12/2026. Solo con sesión de AURZANE ID.
// Solo http/https a direcciones públicas, sin puertos raros, máximo 10 MB y solo imágenes. No guarda nada.
header('Cache-Control: no-store');
function fallo($c, $m) { http_response_code($c); header('Content-Type: application/json; charset=utf-8'); echo json_encode(['error' => $m], JSON_UNESCAPED_UNICODE); exit; }
$tk = preg_replace('/^Bearer\s+/i', '', $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '');
if (!$tk) fallo(401, 'Inicia sesión para usar enlaces');
$ch = curl_init('https://chtfpqwrrarfdjcivlad.supabase.co/auth/v1/user');
curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 10,
  CURLOPT_HTTPHEADER => ['apikey: sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw', 'Authorization: Bearer ' . $tk]]);
curl_exec($ch);
if (curl_getinfo($ch, CURLINFO_HTTP_CODE) !== 200) fallo(401, 'Tu sesión caducó: vuelve a entrar');
$u = trim((string)($_GET['u'] ?? '')); $datos = false; $code = 0;
for ($salto = 0; $salto < 4; $salto++) {
  $p = parse_url($u); $esq = strtolower($p['scheme'] ?? '');
  if (!$p || !in_array($esq, ['http', 'https'], true) || empty($p['host']) || isset($p['user'])) fallo(400, 'El enlace no es válido');
  $host = $p['host']; $ips = filter_var($host, FILTER_VALIDATE_IP) ? [$host] : (gethostbynamel($host) ?: []);
  if (!$ips) fallo(400, 'No se encuentra esa web');
  foreach ($ips as $ip) if (!filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE)) fallo(400, 'Ese enlace no está permitido');
  $port = (int)($p['port'] ?? ($esq === 'https' ? 443 : 80));
  if (!in_array($port, [80, 443], true)) fallo(400, 'Ese enlace no está permitido');
  $ch = curl_init($u);
  curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => false, CURLOPT_TIMEOUT => 20, CURLOPT_CONNECTTIMEOUT => 8,
    CURLOPT_RESOLVE => [$host . ':' . $port . ':' . $ips[0]], CURLOPT_USERAGENT => 'Mozilla/5.0 (compatible; AURZANE-OVP/1.0; +https://aurzane.com; hola@aurzane.com)', CURLOPT_HTTPHEADER => ['Accept: image/avif,image/webp,image/png,image/svg+xml,image/*;q=0.8'],
    CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS, CURLOPT_NOPROGRESS => false,
    CURLOPT_PROGRESSFUNCTION => function ($r, $dt, $d) { return ($dt > 10485760 || $d > 10485760) ? 1 : 0; }]);
  $datos = curl_exec($ch); $code = curl_getinfo($ch, CURLINFO_HTTP_CODE); $loc = curl_getinfo($ch, CURLINFO_REDIRECT_URL);
  if ($code >= 300 && $code < 400 && $loc) { $u = $loc; continue; }
  break;
}
if ($datos === false || $code !== 200) fallo(400, 'La web no dejó descargar la imagen');
if (strlen($datos) > 10485760) fallo(400, 'La imagen pesa más de 10 MB');
$m = (new finfo(FILEINFO_MIME_TYPE))->buffer($datos);
if (preg_match('#^(text/(xml|plain|html)|application/xml)$#', $m) && preg_match('/<svg[\s>]/i', substr($datos, 0, 4096))) $m = 'image/svg+xml';
if (!preg_match('#^image/(png|jpeg|webp|gif|svg\+xml|avif|bmp)$#', $m)) fallo(400, 'Ese enlace no es una imagen');
header('Content-Type: ' . $m); header('X-Content-Type-Options: nosniff'); header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'");
echo $datos;
'''
if guardar(os.path.join(pub, 'imagen-remota.php'), PHP_IMG): print('imagen-remota.php listo')

# ---------------------------------------------------------------- 5. países para «Dónde estudiar»
PHP_PAISES = r'''<?php
// Países para «Dónde estudiar» del portal (06/12/2026): los mismos datos que la app Universidades, leídos del catálogo de NEXUS
// en este mismo servidor (universidades/datos/app/indice.json y acceso.json). carreras = el país tiene buscador de carreras.
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: public, max-age=3600');
$d = dirname(__DIR__, 2) . '/nexus.aurzane.com/public_html/universidades/datos/';
$ind = json_decode(@file_get_contents($d . 'app/indice.json') ?: '', true) ?: ['paises' => []];
$acc = json_decode(@file_get_contents($d . 'app/acceso.json') ?: '', true) ?: [];
$out = [];
foreach ($ind['paises'] as $p) {
  if (empty($p['iso']) || empty($p['slug'])) continue;
  $out[] = ['iso' => $p['iso'], 'nombre' => $p['nombre'], 'slug' => $p['slug'], 'instituciones' => (int)($p['instituciones'] ?? 0),
            'carreras' => is_file($d . $p['slug'] . '-carreras.json')];
}
foreach ($acc as $k => &$a) { if (is_array($a)) unset($a['_nota']); } unset($a); unset($acc['_nota']);
echo json_encode(['paises' => $out, 'acceso' => $acc, 'generado' => $ind['generado'] ?? ''], JSON_UNESCAPED_UNICODE);
'''
if guardar(os.path.join(pub, 'paises-estudiar.php'), PHP_PAISES): print('paises-estudiar.php listo')

# ---------------------------------------------------------------- 6. «Dónde estudiar» por país en el portal
f = os.path.join(pub, 'portal.html'); s = open(f, encoding='utf-8').read(); s0 = s
PAGINA = '''<!-- DÓNDE ESTUDIAR (ovp-donde-pais) -->
      <div class="page" id="page-estudiar">
        <div class="page-head"><div><h2>Dónde estudiar</h2><p id="ovEstIntro">Las carreras que salen en tu informe y dónde se estudian en tu país.</p></div></div>
        <div class="ov-nota ov-pais">
          <label for="ovPais">País donde quieres estudiar</label>
          <span><select id="ovPais" aria-describedby="ovPaisAyuda"><option value="">Cargando países…</option></select><small id="ovPaisAyuda">Puedes cambiarlo si piensas estudiar en otro país.</small></span>
        </div>
        <div class="ov-nota" id="ovNotaCaja">
          <label for="ovNota">Tu nota de admisión <small>(sobre 14, si ya la sabes)</small></label>
          <span><input type="number" id="ovNota" min="5" max="14" step="0.01" inputmode="decimal" placeholder="Ej. 10,5"><a href="https://nexus.aurzane.com/calculadora-nota-pau/" target="_blank" rel="noopener">No la sé: calcúlala</a></span>
        </div>
        <div id="ovEstudiar"></div>
        <div id="ovAcceso"></div>
        <h3 class="ov-sec-t" style="margin:34px 0 14px;">Herramientas de NEXUS</h3>
        <div class="ov-herr" id="ovHerr"></div>
        <p class="ov-pie" id="ovPie"></p>
      </div>
<!-- /DÓNDE ESTUDIAR (ovp-donde-pais) -->

'''
s2 = entre(s, '<!-- DÓNDE ESTUDIAR (ovp-donde-pais) -->', '<!-- /DÓNDE ESTUDIAR (ovp-donde-pais) -->\n\n', PAGINA)
if s2 is None:
    s2 = entre(s, '      <!-- DÓNDE ESTUDIAR -->\n', '      <!-- MI CUENTA -->', PAGINA + '      <!-- MI CUENTA -->')
if s2 is None: print('AVISO: no encuentro la página «Dónde estudiar» en portal.html')
else: s = s2

CSS = '''<style id="ovp-donde-pais-css">
.ov-pais select{min-width:220px;background:var(--navy-3);border:1px solid var(--line-2);border-radius:10px;padding:10px 12px;font:600 .95rem 'Instrument Sans',sans-serif;color:var(--ink)}
.ov-acc{background:var(--navy-2);border:1px solid var(--line);border-radius:16px;margin:4px 0 8px}
.ov-acc>summary{cursor:pointer;list-style:none;padding:18px 22px;font-weight:600;display:flex;justify-content:space-between;gap:12px;align-items:center}
.ov-acc>summary::-webkit-details-marker{display:none}.ov-acc>summary::after{content:'▾';color:var(--gold-light);transition:transform var(--dur)}.ov-acc[open]>summary::after{transform:rotate(180deg)}
.ov-acc>summary small{display:block;font-weight:400;color:var(--ink-3);font-size:.84rem;margin-top:2px}
.ov-acc-in{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px 26px;padding:0 22px 20px;border-top:1px solid var(--line)}
.ov-acc-in h4{font-size:.95rem;margin:16px 0 8px;color:var(--gold-light)}
.ov-acc-in ol,.ov-acc-in ul{margin:0;padding-left:20px;color:var(--ink-2);font-size:.88rem;line-height:1.55}.ov-acc-in li{margin-bottom:5px}
.ov-acc-in a{color:var(--gold-light)}.ov-acc .ov-pie{padding:0 22px 18px;margin:0}
</style>
'''
if 'id="ovp-donde-pais-css"' not in s:
    s = s.replace('</head>', CSS + '</head>', 1)

JS_INI = '  /* ovp-donde-pais: inicio */'
JS_FIN = '  /* ovp-donde-pais: fin */\n'
JS = r'''  /* ovp-donde-pais: inicio */
  // «Dónde estudiar» por país (06/12/2026). El país se elige en la página; por defecto, el de la zona horaria o el idioma del navegador.
  const OV_ZONAS = { 'Europe/Madrid':'es', 'Atlantic/Canary':'es', 'Africa/Ceuta':'es', 'America/Guayaquil':'ec', 'Pacific/Galapagos':'ec',
    'America/Mexico_City':'mx', 'America/Monterrey':'mx', 'America/Cancun':'mx', 'America/Merida':'mx', 'America/Chihuahua':'mx', 'America/Hermosillo':'mx',
    'America/Mazatlan':'mx', 'America/Tijuana':'mx', 'America/Matamoros':'mx', 'America/Bahia_Banderas':'mx', 'America/Bogota':'co', 'America/Lima':'pe',
    'America/Santiago':'cl', 'America/Punta_Arenas':'cl', 'America/Argentina/Buenos_Aires':'ar', 'America/Buenos_Aires':'ar', 'America/Argentina/Cordoba':'ar',
    'America/Argentina/Mendoza':'ar', 'America/Caracas':'ve', 'America/La_Paz':'bo', 'America/Montevideo':'uy', 'America/Asuncion':'py',
    'America/Sao_Paulo':'br', 'America/Costa_Rica':'cr', 'America/Panama':'pa', 'America/Guatemala':'gt', 'America/Tegucigalpa':'hn',
    'America/El_Salvador':'sv', 'America/Managua':'ni', 'America/Havana':'cu', 'America/Santo_Domingo':'do', 'America/Puerto_Rico':'pr',
    'Europe/London':'gb', 'Europe/Lisbon':'pt', 'Europe/Paris':'fr', 'Europe/Berlin':'de', 'Europe/Rome':'it', 'America/New_York':'us',
    'America/Chicago':'us', 'America/Denver':'us', 'America/Los_Angeles':'us', 'America/Toronto':'ca', 'America/Vancouver':'ca' };
  // países donde los nombres de las carreras del catálogo están en español o portugués: ahí se busca la carrera directamente
  const OV_BUSCA_NOMBRE = new Set(['es','ec','mx','co','ar','cl','pe','bo','ve','uy','py','cr','pa','gt','hn','sv','ni','cu','do','pr','br','pt']);
  let OV_PAISES = null, ovPaisesPromesa = null;
  function ovPaisesCargar(){
    if(!ovPaisesPromesa) ovPaisesPromesa = fetch('paises-estudiar.php').then(r => r.ok ? r.json() : null)
      .then(d => { OV_PAISES = d && d.paises && d.paises.length ? d : null; ovPaisesSelector(); return OV_PAISES; }).catch(() => null);
    return ovPaisesPromesa;
  }
  function ovPaisInfo(iso){ return (OV_PAISES && OV_PAISES.paises.find(p => p.iso === iso)) || null; }
  function ovPaisAuto(){
    let iso = '';
    try { iso = OV_ZONAS[Intl.DateTimeFormat().resolvedOptions().timeZone] || ''; } catch(e){}
    if(!iso) for(const l of (navigator.languages || [navigator.language || ''])){ const m = /-([A-Za-z]{2})$/.exec(l || ''); if(m){ iso = m[1].toLowerCase(); break; } }
    return iso || 'es';
  }
  function ovPais(){
    let g = ''; try { g = localStorage.getItem('aurzane-ovp-pais') || ''; } catch(e){}
    const iso = g || ovPaisAuto();
    return (!OV_PAISES || ovPaisInfo(iso)) ? iso : 'es';
  }
  function ovAprox(n){ if(n < 100) return String(n); const k = n < 1000 ? Math.floor(n / 10) * 10 : Math.floor(n / 1000) * 1000; return k.toLocaleString('es-ES') + (k === n ? '' : '+'); }
  function ovPaisesSelector(){
    const sel = document.getElementById('ovPais'); if(!sel || !OV_PAISES) return;
    const actual = ovPais(), cerca = [], resto = [];
    OV_PAISES.paises.slice().sort((a, b) => a.nombre.localeCompare(b.nombre, 'es')).forEach(p => (OV_BUSCA_NOMBRE.has(p.iso) ? cerca : resto).push(p));
    const opt = p => `<option value="${p.iso}"${p.iso === actual ? ' selected' : ''}>${escapeHtml(p.nombre)}</option>`;
    sel.innerHTML = `<optgroup label="España, Portugal e Iberoamérica">${cerca.map(opt).join('')}</optgroup><optgroup label="Resto del mundo">${resto.map(opt).join('')}</optgroup>`;
    if(!sel.dataset.ovp){ sel.dataset.ovp = '1'; sel.addEventListener('change', () => { try { localStorage.setItem('aurzane-ovp-pais', sel.value); } catch(e){} pintarEstudiar(); }); }
  }
  function ovUrlCarrera(c){
    const iso = ovPais(), p = ovPaisInfo(iso);
    if(iso === 'es' || !p){
      const n = ovNota();
      return 'https://nexus.aurzane.com/universidades/que-puedo-estudiar/?carrera=' + encodeURIComponent(ovBusqueda(c)) + (n ? '&nota=' + encodeURIComponent(n) : '');
    }
    const base = 'https://nexus.aurzane.com/universidades/' + p.slug + '/';
    return p.carreras && OV_BUSCA_NOMBRE.has(iso) ? base + '?q=' + encodeURIComponent(c.replace(/\s*\/.*$/, '').trim()) : base;
  }
  function ovAccesoHtml(iso, nombre){
    const A = (OV_PAISES && OV_PAISES.acceso) || {}, a = A[iso], g = A._general || {};
    const d = a || g; if(!d || !(d.pasos || []).length) return '';
    const li = x => `<li>${escapeHtml(x)}</li>`;
    const cal = (d.calendario || []).map(c => `<li><b>${escapeHtml(c.cuando || '')}</b>: ${escapeHtml(c.que || '')}</li>`).join('');
    const enl = (d.enlaces || []).map(e => `<li><a href="${escapeHtml(e.url)}" target="_blank" rel="noopener">${escapeHtml(e.t || e.url)}</a></li>`).join('');
    return `<details class="ov-acc"><summary><span>Cómo se entra a la universidad en ${escapeHtml(nombre)}<small>${escapeHtml(a && a.examen ? a.examen : 'Pasos generales y documentos que suelen pedir')}</small></span></summary>
      <div class="ov-acc-in"><div><h4>Pasos</h4><ol>${(d.pasos || []).map(li).join('')}</ol></div>
      <div><h4>Documentos</h4><ul>${(d.documentos || g.documentos || []).map(li).join('')}</ul></div>
      ${cal ? `<div><h4>Calendario orientativo</h4><ul>${cal}</ul></div>` : ''}${enl ? `<div><h4>Webs oficiales</h4><ul>${enl}</ul></div>` : ''}</div>
      <p class="ov-pie">Las fechas y los requisitos cambian cada año: confírmalos siempre en la web oficial y en la de cada universidad.</p></details>`;
  }
  function ovPintarPais(){
    const iso = ovPais(), p = ovPaisInfo(iso), nombre = p ? p.nombre : 'España', es = iso === 'es';
    const intro = document.getElementById('ovEstIntro'), caja = document.getElementById('ovNotaCaja');
    const herr = document.getElementById('ovHerr'), pie = document.getElementById('ovPie'), acc = document.getElementById('ovAcceso');
    if(intro) intro.textContent = es ? 'Las carreras que salen en tu informe, dónde se estudian en España y con qué nota se entró el último curso.'
                                     : 'Las carreras que salen en tu informe, dónde se estudian en ' + nombre + ' y cómo es el acceso a la universidad.';
    if(caja) caja.hidden = !es;
    if(acc) acc.innerHTML = OV_PAISES ? ovAccesoHtml(iso, nombre) : '';
    const n = ovNota(), h = (url, t, d) => `<a class="ov-h" href="${url}" target="_blank" rel="noopener"><b>${t}</b><span>${d}</span></a>`;
    if(herr) herr.innerHTML = es
      ? h('https://nexus.aurzane.com/universidades/que-puedo-estudiar/' + (n ? '?nota=' + encodeURIComponent(n) : ''), '¿Qué puedo estudiar con mi nota?', 'Todas las carreras públicas a las que llegas, por comunidad.')
        + h('https://nexus.aurzane.com/universidades/notas-de-corte/', 'Notas de corte', 'La nota oficial de cada grado en cada universidad.')
        + h('https://nexus.aurzane.com/universidades/espana/', 'Universidades de España', 'Fichas con titulaciones, precios y ubicación.')
        + h('https://nexus.aurzane.com/calculadora-nota-pau/', 'Calculadora de nota de la PAU', 'Tu nota de admisión sobre 14 con las ponderaciones.')
      : (p ? h('https://nexus.aurzane.com/universidades/' + p.slug + '/', 'Universidades de ' + escapeHtml(nombre), (p.instituciones ? ovAprox(p.instituciones) + ' instituciones, ' : '') + (p.carreras ? 'con su oferta de carreras y su web.' : 'con su web y ubicación.')) : '')
        + h('https://nexus.aurzane.com/universidades/paises/', 'Estudiar en otro país', 'Universidades de ' + (OV_PAISES ? ovAprox(OV_PAISES.paises.length) : 'muchos') + ' países, para comparar.')
        + h('https://nexus.aurzane.com/universidades/mi-lista/', 'Mi lista de universidades', 'Guarda las que te interesan y compáralas con calma.');
    if(pie) pie.textContent = es
      ? 'Datos de notas de corte del Ministerio de Ciencia, Innovación y Universidades (QEDU), cupo general y universidades públicas. Cambian cada año: tómalas como orientación.'
      : 'Catálogo de universidades de NEXUS, con fuentes oficiales de cada país. La oferta y los requisitos cambian: confírmalos en la web de cada universidad.';
  }
  /* ovp-donde-pais: fin */
'''
if JS_INI in s:
    s = entre(s, JS_INI, JS_FIN, JS)
else:
    m = re.search(r"  function ovUrlCarrera\(c\)\{\n    const n = ovNota\(\);\n    return 'https://nexus\.aurzane\.com/universidades/que-puedo-estudiar/\?carrera=' [^\n]*\n  \}\n", s)
    if m: s = s[:m.start()] + JS + s[m.end():]
    else: print('AVISO: no encuentro ovUrlCarrera en portal.html')
# pintarEstudiar: cargar los países la primera vez y pintar lo propio del país
VIEJO = "    const q = document.getElementById('ovHQue');\n    if(q) q.href = 'https://nexus.aurzane.com/universidades/que-puedo-estudiar/' + (n ? '?nota=' + encodeURIComponent(n) : '');\n"
NUEVO = "    if(!OV_PAISES){ ovPaisesCargar().then(d => { if(d) pintarEstudiar(); }); }\n    ovPintarPais();   /* ovp-donde-pais */\n"
if VIEJO in s: s = s.replace(VIEJO, NUEVO, 1)
elif '/* ovp-donde-pais */' not in s: print('AVISO: no encuentro dónde pintar el país en pintarEstudiar')
s = s.replace("<p>Toca una carrera para ver en qué universidades se estudia y su nota de corte${n ? ' comparada con tu ' + escapeHtml(n.replace('.', ',')) : ''}.</p>",
              "<p>${ovPais() === 'es' ? `Toca una carrera para ver en qué universidades se estudia y su nota de corte${n ? ' comparada con tu ' + escapeHtml(n.replace('.', ',')) : ''}.` : 'Toca una carrera para ver en qué universidades de ' + escapeHtml((ovPaisInfo(ovPais()) || {}).nombre || 'tu país') + ' se estudia.'}</p>")
s = s.replace("Después podrás ver dónde se estudian y con qué nota.</p>", "Después podrás ver dónde se estudian${ovPais() === 'es' ? ' y con qué nota' : ''}.</p>")
s = s.replace('aria-label="Dónde estudiar ${escapeHtml(c)} (abre NEXUS)"', 'aria-label="Dónde estudiar ${escapeHtml(c)} (abre NEXUS en otra pestaña)"')
if guardar(f, s): print('portal.html: «Dónde estudiar» por país')
