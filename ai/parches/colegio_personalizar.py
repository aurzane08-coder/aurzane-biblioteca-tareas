"""El colegio personaliza su membrete (06/12/2026, petición de Adrián): en ovp.aurzane.com/colegio.html, las personas a las que
la administración dio acceso cambian el color, el escudo y la firma de su orientador/a. Se aplica al momento (base de datos:
ovp-panel/colegios5.sql, función colegio_personalizar), queda registrado y Adrián lo puede deshacer desde el admin.
El informe muestra la firma del colegio junto a la del psicólogo de AURZANE.
Repetible (marcadores). Copia previa de cada archivo en ovp.aurzane.com/eliminar/colegio-personalizar-FECHA/."""
import os, re, sys, glob, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'ovp.aurzane.com', 'public_html')
V = '20261206c'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'colegio-personalizar-' + hoy, os.path.relpath(ruta, pub))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta, 'w', encoding='utf-8').write(nuevo); return True


# 1. el informe lee también la firma del membrete
f = os.path.join(pub, 'informe-opciones.js'); s = open(f, encoding='utf-8').read()
s2 = s.replace("activo,escudo_url,enfoque')", "activo,escudo_url,enfoque,firma_nombre,firma_cargo,firma_registro,firma_url')")
if guardar(f, s2): print('informe-opciones.js: lee la firma del colegio')

# 2. el informe: si el colegio tiene firma, firma solo su profesional (06/12/2026: Adrián no quiere su firma en esos informes)
#    y el pie lleva «Elaborado con AURZANE OVP · @aurzane · aurzane.com» en los informes con membrete de un colegio
f = os.path.join(pub, 'informe-v2.js'); s = open(f, encoding='utf-8').read()
s = re.sub(r"\n[^\n]*/\* firma-colegio \*/", '', s)   # versión anterior (las dos firmas juntas)
if '/* firma-colegio-v2 */' not in s:
    m = re.search(r"(      '<div class=\"signature-block\">' \+\n.*?)'</div>' \+\n(      '<div class=\"report-footer\"><span>' \+ marca[^\n]*?)'</span><span>Documento confidencial</span></div>';", s, re.S)
    if m:
        prof = m.group(1).rstrip()
        prof = prof[:-1] if prof.endswith('+') else prof
        COL = ("'<div class=\"signature-block sig-colegio\">' + "
               "(membrete.firma_url ? '<img class=\"sig-img\" src=\"' + esc(membrete.firma_url) + '\" alt=\"Firma de ' + txt(membrete.firma_nombre || marca) + '\" crossorigin=\"anonymous\" style=\"margin:0 auto 6px\">' : '<div class=\"sig-line\">' + txt(membrete.firma_nombre) + '</div>') + "
               "(membrete.firma_nombre ? '<div class=\"sig-name\">' + txt(membrete.firma_nombre) + '</div>' : '') + "
               "'<div class=\"sig-title\">' + (membrete.firma_cargo ? txt(membrete.firma_cargo) + ' · ' : '') + marca + '</div>' + "
               "(membrete.firma_registro ? '<div class=\"sig-reg\">' + txt(membrete.firma_registro) + '</div>' : '') + '</div>'")
        nuevo_ = ("      ((membrete.firma_nombre || membrete.firma_url) ? " + COL + " : (\n" + prof.strip() + " + '</div>')) + /* firma-colegio-v2 */\n"
                  + m.group(2) + "'</span>' + (marca !== 'AURZANE' ? '<span>Elaborado con AURZANE OVP · @aurzane · aurzane.com</span>' : '') + '<span>Documento confidencial</span></div>';")
        s = s[:m.start()] + nuevo_ + s[m.end():]
    else: print('AVISO: no encuentro la firma del informe en informe-v2.js')
ACARGO = "Profesional a cargo: <b>' + aCargo + '</b>' + (firmaRegistro ? ', ' + firmaRegistro : '') + '.</p>'"
if ACARGO in s and 'firma-colegio-cargo' not in s:
    s = s.replace(ACARGO, "Profesional a cargo: <b>' + ((membrete.firma_nombre) ? txt(membrete.firma_nombre) + (membrete.firma_cargo ? ', ' + txt(membrete.firma_cargo) : '') + '</b>' + (membrete.firma_registro ? ', ' + txt(membrete.firma_registro) : '') : aCargo + '</b>' + (firmaRegistro ? ', ' + firmaRegistro : '')) + '.</p>' /* firma-colegio-cargo */", 1)
if guardar(f, s): print('informe-v2.js: firma del colegio en lugar de la de AURZANE y pie @aurzane')

# 3. versiones nuevas para que los navegadores no usen las copias viejas
for h in glob.glob(os.path.join(pub, '*.html')):
    s = open(h, encoding='utf-8').read()
    s2 = re.sub(r'(informe-(?:opciones|v2)\.js)\?v=[\w-]+', r'\1?v=' + V, s)
    if guardar(h, s2): print('versiones al día en', os.path.basename(h))

# 4. sección «Personaliza tu membrete» en el panel del colegio
f = os.path.join(pub, 'colegio.html'); s = open(f, encoding='utf-8').read()
CAJA = '''<!-- colegio_personalizar: caja -->
    <section class="caja" aria-labelledby="tPer" id="cajaPer" hidden>
      <details id="perDet"><summary><h2 id="tPer" style="display:inline">Personaliza el membrete de tu colegio</h2></summary>
      <p class="aviso-priv" style="margin-top:8px">Así salen los informes de tus estudiantes: el color de la banda, el escudo y la firma de vuestro orientador u orientadora, que firma el informe en lugar del psicólogo de AURZANE. Los cambios se aplican al momento.</p>
      <div class="per-prev" id="perPrev"><img id="perEscPrev" alt="" hidden><div><b id="perNomPrev"></b><small>Informe Integrado de Orientación Vocacional-Profesional</small></div></div>
      <div class="per-rej">
        <label>Color principal<input type="color" id="perColor" value="#C7B99B"></label>
        <div class="per-campo per-img"><span>Escudo</span>
          <div class="per-drop" id="perEscDrop" tabindex="0" role="button" aria-label="Subir el escudo: arrástralo, pégalo o elige un archivo"><span>Arrastra aquí el escudo, pégalo con Ctrl+V o <u>elige un archivo</u></span><input type="file" id="perEscFile" accept="image/*" hidden></div>
          <div class="per-fila"><input id="perEscUrl" type="url" inputmode="url" placeholder="…o pega el enlace de la imagen (https://…)"><button type="button" class="btn btn-g btn-s" id="perEscUrlBtn">Usar enlace</button><button type="button" class="btn btn-g btn-s" id="perEscQuitar">Quitar</button></div>
          <small>PNG, JPG, WebP, SVG, GIF o AVIF, desde el ordenador o el móvil. El fondo blanco se quita solo y la imagen queda guardada en AURZANE: no pasa nada si luego la borras de tu equipo.</small></div>
        <label>Nombre de quien firma<input id="perFNom" maxlength="120" placeholder="Ej. Lcda. Ana Pérez"></label>
        <label>Cargo<input id="perFCar" maxlength="120" placeholder="Ej. Coordinadora del DECE"></label>
        <label>Registro profesional (opcional)<input id="perFReg" maxlength="120" placeholder="Ej. Registro SENESCYT N.º …"></label>
        <div class="per-campo per-img"><span>Firma manuscrita (opcional)</span>
          <div class="per-drop" id="perFirDrop" tabindex="0" role="button" aria-label="Subir la firma: arrástrala, pégala o elige un archivo"><img id="perFirPrev" alt="Firma" hidden><span>Arrastra aquí la firma, pégala con Ctrl+V o <u>elige un archivo</u></span><input type="file" id="perFirFile" accept="image/*" hidden></div>
          <div class="per-fila"><input id="perFirUrl" type="url" inputmode="url" placeholder="…o pega el enlace de la imagen (https://…)"><button type="button" class="btn btn-g btn-s" id="perFirUrlBtn">Usar enlace</button><button type="button" class="btn btn-g btn-s" id="perFirQuitar">Quitar</button></div>
          <small>Mejor una foto de la firma sobre papel blanco: el papel se quita solo y queda solo el trazo.</small></div>
      </div>
      <div class="per-fila" style="margin-top:14px"><button type="button" class="btn btn-p" id="perGuardar">Guardar cambios</button><span id="perMsg" role="status" aria-live="polite"></span></div>
      </details>
    </section>
    <section class="caja" aria-labelledby="tEsc" id="cajaEsc">
      <h2 id="tEsc">Escríbenos</h2>
      <p class="aviso-priv">¿Algo que mejorar, una duda o una idea para tu colegio? Lo leemos todo y te respondemos a tu correo.</p>
      <form id="escForm" class="per-rej" style="grid-template-columns:1fr">
        <label>Tipo<select id="escTipo"><option value="sugerencia">Recomendación o idea</option><option value="otro">Duda o consulta</option><option value="pagina">Algo no funciona</option></select></label>
        <label>Mensaje<textarea id="escTxt" rows="4" maxlength="2000" placeholder="Cuéntanos qué te gustaría o qué has notado…" style="width:100%"></textarea></label>
        <div class="per-fila"><button type="submit" class="btn btn-p">Enviar</button><span id="escMsg" role="status" aria-live="polite"></span></div>
      </form>
    </section>
<!-- /colegio_personalizar: caja -->
'''
SCRIPT = r'''<!-- colegio_personalizar: script -->
<style>
#cajaPer summary{cursor:pointer;list-style:none}#cajaPer summary::-webkit-details-marker{display:none}#cajaPer summary::after{content:" ▾";color:var(--sua,#888)}
.per-prev{display:flex;gap:14px;align-items:center;padding:16px 18px;border-radius:12px;margin:12px 0 16px;background:var(--per,#C7B99B);color:var(--per-t,#1A1A1A)}
.per-prev img{height:52px;width:auto;max-width:90px;object-fit:contain}.cab img{background:transparent!important;padding:0!important;filter:drop-shadow(0 0 1px rgba(255,255,255,.35))}
.per-img{grid-column:1/-1}.per-drop{display:flex;gap:12px;align-items:center;justify-content:center;min-height:76px;padding:14px;border:1.5px dashed rgba(128,128,128,.5);border-radius:12px;cursor:pointer;text-align:center;font-size:.9rem;color:var(--sua,#9aa)}
.per-drop:hover,.per-drop:focus-visible,.per-drop.sobre{border-color:var(--gold,#C7B99B);color:var(--ink);outline:none}.per-drop.sobre{background:rgba(199,185,155,.08)}.per-drop img{max-height:52px;max-width:160px;background:#fff;border-radius:6px;padding:2px}
.per-img .per-fila input{flex:1 1 220px;min-width:0}.per-prev b{display:block;font-size:1.05rem}.per-prev small{opacity:.85}
.per-rej{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}.per-rej label,.per-campo{display:flex;flex-direction:column;gap:6px;font-size:.9rem}
#cajaPer input:not([type=color]):not([type=file]),#escForm select,#escForm textarea{background:var(--navy-3);color:var(--ink);border:1px solid var(--line-2);border-radius:10px;padding:10px 12px;font:inherit;width:100%;box-sizing:border-box}#escForm textarea{resize:vertical;min-height:110px}.per-rej input[type=color]{height:44px;padding:3px;width:100%;border:1px solid var(--line-2);border-radius:10px;background:var(--navy-3)}.per-fila{display:flex;gap:8px;align-items:center;flex-wrap:wrap}#perMsg{font-size:.88rem}
</style>
<script>
/* colegio_personalizar (06/12/2026): el equipo del colegio cambia color, escudo y firma de su membrete */
(function(){
  var sb = crearClienteAurzaneID('https://chtfpqwrrarfdjcivlad.supabase.co', 'sb_publishable___1v6VjDew0l8uGfMyb9Nw_YyCLTPPw');
  var $ = function(i){ return document.getElementById(i); }, ID = null, P = {};
  function textoBanda(c){ if(window.ovpTextoBanda) return window.ovpTextoBanda(c); var n = parseInt(c.slice(1), 16), r = n >> 16, g = n >> 8 & 255, b = n & 255; return (r * 299 + g * 587 + b * 114) / 1000 > 150 ? '#1A1A1A' : '#FFFFFF'; }
  function prev(){
    var c = $('perColor').value, box = $('perPrev'); box.style.setProperty('--per', c); box.style.setProperty('--per-t', textoBanda(c));
    $('perNomPrev').textContent = $('colNombre').textContent;
    if(P.escudo_url){ $('perEscPrev').src = P.escudo_url; $('perEscPrev').hidden = false; } else $('perEscPrev').hidden = true;
    if(P.firma_url){ $('perFirPrev').src = P.firma_url; $('perFirPrev').hidden = false; } else $('perFirPrev').hidden = true;
  }
  async function cargar(){
    var id = null; try { id = localStorage.getItem('aurzane-colegio'); } catch(e){}
    if(!id || id === ID) return; ID = id;
    var r = await sb.rpc('colegio_personalizacion', { p_membrete: id });
    if(r.error || !r.data){ $('cajaPer').hidden = true; return; }
    P = r.data; $('cajaPer').hidden = false;
    $('perColor').value = /^#[0-9a-f]{6}$/i.test(P.color_banda || '') ? P.color_banda : (/^#[0-9a-f]{6}$/i.test(P.color_acento || '') ? P.color_acento : '#C7B99B');
    $('perFNom').value = P.firma_nombre || ''; $('perFCar').value = P.firma_cargo || ''; $('perFReg').value = P.firma_registro || '';
    $('perMsg').textContent = ''; prev();
  }
  async function aCanvas(fuente, max){
    var url = URL.createObjectURL(fuente);
    try {
      var img = new Image(); img.src = url;
      try { await img.decode(); } catch(e){ throw new Error('no se puede leer ese formato. Prueba con PNG o JPG (en iPhone vale una captura de pantalla).'); }
      var w0 = img.naturalWidth || max, h0 = img.naturalHeight || max, k = Math.min(1, max / Math.max(w0, h0));
      var c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w0 * k)); c.height = Math.max(1, Math.round(h0 * k));
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      return c;
    } finally { URL.revokeObjectURL(url); }
  }
  var DEST = { escudo:'escudo_url', firma:'firma_url' }, ultimo = 'escudo';
  async function subirBlob(f, tipo){
    if(!f || !ID) return; ultimo = tipo;
    if(f.type && !/^image\//.test(f.type)){ $('perMsg').textContent = 'Eso no es una imagen. Usa PNG, JPG, WebP, SVG, GIF o AVIF.'; return; }
    if(f.size > 15 * 1048576){ $('perMsg').textContent = 'La imagen pesa más de 15 MB.'; return; }
    $('perMsg').textContent = 'Preparando la imagen…';
    try {
      var c = await aCanvas(f, tipo === 'firma' ? 900 : 600);
      if(window.ovpLimpiarFondo) c = window.ovpLimpiarFondo(c);   // sin el fondo blanco y sin márgenes vacíos
      var b = await new Promise(function(ok, mal){ c.toBlob(function(x){ x ? ok(x) : mal(new Error('no se pudo preparar la imagen')); }, 'image/png'); });
      if(b.size > 2 * 1048576) throw new Error('pesa demasiado incluso optimizada');
      $('perMsg').textContent = 'Subiendo…';
      var ruta = 'col/' + ID + '/' + tipo + '-' + Date.now() + '.png';
      var up = await sb.storage.from('escudos').upload(ruta, b, { contentType:'image/png', cacheControl:'31536000', upsert:false });
      if(up.error) throw new Error(up.error.message);
      P[DEST[tipo]] = sb.storage.from('escudos').getPublicUrl(ruta).data.publicUrl; prev();
      $('perMsg').textContent = 'Imagen lista, sin fondo blanco y guardada en AURZANE. Pulsa «Guardar cambios».';
    } catch(e){ $('perMsg').textContent = 'No se pudo usar la imagen: ' + e.message; }
  }
  async function desdeEnlace(u, tipo){
    u = String(u || '').trim(); if(!u) return; ultimo = tipo;
    if(/^file:|^[a-z]:\\|^\//i.test(u)){ $('perMsg').textContent = 'Ese enlace es de tu ordenador y nadie más lo vería. Arrastra el archivo o pulsa «elige un archivo».'; return; }
    if(/^data:image\//i.test(u)){ try { return subirBlob(await (await fetch(u)).blob(), tipo); } catch(e){ $('perMsg').textContent = 'No se pudo leer esa imagen.'; return; } }
    if(!/^https?:\/\//i.test(u)){ $('perMsg').textContent = 'El enlace tiene que empezar por https://'; return; }
    $('perMsg').textContent = 'Descargando la imagen…';
    var b = null;
    try { var r = await fetch(u, { mode:'cors', credentials:'omit' }); if(r.ok) b = await r.blob(); } catch(e){}
    if(!b || !/^image\//.test(b.type || '')){
      try {
        var ses = (await sb.auth.getSession()).data.session;
        var r2 = await fetch('imagen-remota.php?u=' + encodeURIComponent(u), { headers:{ Authorization:'Bearer ' + (ses ? ses.access_token : '') } });
        if(!r2.ok){ var j = {}; try { j = await r2.json(); } catch(e){} throw new Error(j.error || 'no se pudo descargar'); }
        b = await r2.blob();
      } catch(e){ $('perMsg').textContent = 'No se pudo usar ese enlace: ' + e.message + '. Prueba a descargar la imagen y arrastrarla aquí.'; return; }
    }
    return subirBlob(b, tipo);
  }
  function zona(tipo, drop, file, url, btn){
    drop = $(drop); file = $(file); url = $(url); btn = $(btn);
    drop.addEventListener('click', function(e){ if(e.target !== file) file.click(); });
    drop.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); file.click(); } });
    drop.addEventListener('focus', function(){ ultimo = tipo; }); drop.addEventListener('mouseenter', function(){ ultimo = tipo; });
    ['dragenter', 'dragover'].forEach(function(ev){ drop.addEventListener(ev, function(e){ e.preventDefault(); drop.classList.add('sobre'); }); });
    ['dragleave', 'drop'].forEach(function(ev){ drop.addEventListener(ev, function(){ drop.classList.remove('sobre'); }); });
    drop.addEventListener('drop', function(e){
      e.preventDefault(); var dt = e.dataTransfer, f = dt.files && dt.files[0];
      if(f) return subirBlob(f, tipo);
      var u = dt.getData('text/uri-list') || dt.getData('text/plain'); if(u) desdeEnlace(u.split('\n')[0], tipo);
    });
    file.addEventListener('change', function(){ var f = file.files && file.files[0]; file.value = ''; subirBlob(f, tipo); });
    btn.addEventListener('click', function(){ desdeEnlace(url.value, tipo); url.value = ''; });
    url.addEventListener('keydown', function(e){ if(e.key === 'Enter'){ e.preventDefault(); btn.click(); } });
    url.addEventListener('focus', function(){ ultimo = tipo; });
  }
  zona('escudo', 'perEscDrop', 'perEscFile', 'perEscUrl', 'perEscUrlBtn');
  zona('firma', 'perFirDrop', 'perFirFile', 'perFirUrl', 'perFirUrlBtn');
  // pegar una imagen copiada (Ctrl+V) con la sección abierta: va al escudo o a la firma, según dónde estuviste
  document.addEventListener('paste', function(e){
    if(!$('perDet') || !$('perDet').open || !e.clipboardData) return;
    var it = [].slice.call(e.clipboardData.items || []).find(function(x){ return x.kind === 'file' && /^image\//.test(x.type); });
    if(it){ e.preventDefault(); subirBlob(it.getAsFile(), ultimo); return; }
    var a = document.activeElement; if(a && /INPUT|TEXTAREA/.test(a.tagName)) return;
    var t = (e.clipboardData.getData('text') || '').trim(); if(/^(https?:\/\/|data:image\/)/i.test(t)){ e.preventDefault(); desdeEnlace(t, ultimo); }
  });
  $('perColor').addEventListener('input', prev);
  $('perEscQuitar').onclick = function(){ P.escudo_url = null; prev(); $('perMsg').textContent = 'Escudo quitado. Pulsa «Guardar cambios».'; };
  $('perFirQuitar').onclick = function(){ P.firma_url = null; prev(); $('perMsg').textContent = 'Firma quitada. Pulsa «Guardar cambios».'; };
  $('perGuardar').onclick = async function(){
    var b = this; b.disabled = true; $('perMsg').textContent = 'Guardando…';
    var r = await sb.rpc('colegio_personalizar', { p_membrete: ID, p_color: $('perColor').value, p_escudo: P.escudo_url || '', p_firma_nombre: $('perFNom').value,
      p_firma_cargo: $('perFCar').value, p_firma_registro: $('perFReg').value, p_firma_url: P.firma_url || '' });
    b.disabled = false;
    if(r.error){ $('perMsg').textContent = 'No se pudo guardar: ' + r.error.message; return; }
    P = r.data || P; $('perMsg').textContent = 'Guardado. Los próximos informes ya salen así.';
    if(P.escudo_url){ $('escudo').src = P.escudo_url; $('escudo').hidden = false; } else $('escudo').hidden = true;
    try { if(window.OVPOpciones && OVPOpciones.cargar) OVPOpciones.cargar(sb, true); } catch(e){}
  };
  // «Escríbenos»: llega al buzón de reportes del admin (tipo sugerencia, con el colegio y el correo de quien escribe)
  $('escForm').addEventListener('submit', async function(ev){
    ev.preventDefault(); var t = $('escTxt').value.trim(), m = $('escMsg');
    if(t.length < 5){ m.textContent = 'Escribe un poco más para que podamos ayudarte.'; return; }
    var btn = this.querySelector('button'); btn.disabled = true; m.textContent = 'Enviando…';
    try {
      var ses = (await sb.auth.getSession()).data.session, mail = ses && ses.user ? ses.user.email : null;
      var r = await sb.rpc('reportar_problema', { p_tipo: $('escTipo').value, p_mensaje: '[Colegio: ' + $('colNombre').textContent + '] ' + t, p_url: 'https://ovp.aurzane.com/colegio.html',
        p_referencia: 'colegio:' + (ID || ''), p_email: mail, p_navegador: navigator.userAgent.slice(0, 300) });
      if(r.error) throw new Error(/Demasiados/.test(r.error.message) ? 'Has enviado varios mensajes seguidos. Prueba de nuevo en un rato.' : r.error.message);
      $('escTxt').value = ''; m.textContent = '¡Gracias! Lo hemos recibido y te responderemos a ' + (mail || 'tu correo') + '.';
    } catch(e){ m.textContent = 'No se pudo enviar: ' + e.message; }
    btn.disabled = false;
  });
  // un escudo que no carga (p. ej. una ruta del ordenador, file:///) no deja el icono roto: se oculta
  var esc_ = $('escudo'); if(esc_){ esc_.addEventListener('error', function(){ esc_.hidden = true; }); if(/^file:|^[a-z]:\\/i.test(esc_.getAttribute('src') || '')) esc_.hidden = true; }
  new MutationObserver(function(){ var e2 = $('escudo'); if(e2 && /^file:|^[a-z]:\\/i.test(e2.getAttribute('src') || '')) e2.hidden = true; }).observe($('escudo') || document.body, { attributes:true, attributeFilter:['src'] });
  new MutationObserver(function(){ setTimeout(cargar, 100); }).observe($('colNombre'), { childList:true, characterData:true, subtree:true });
  setTimeout(cargar, 1500);
})();
</script>
<!-- /colegio_personalizar: script -->
'''
s2 = re.sub(r'<!-- colegio_personalizar: caja -->.*?<!-- /colegio_personalizar: caja -->\n', '', s, flags=re.S)
s2 = re.sub(r'<!-- colegio_personalizar: script -->.*?<!-- /colegio_personalizar: script -->\n', '', s2, flags=re.S)
ancla = '    <p class="caja" id="admNota"'
if s2.count(ancla) == 1:
    s2 = s2.replace(ancla, CAJA + ancla)
    i = s2.rfind('</body>'); s2 = s2[:i] + SCRIPT + s2[i:]
    if guardar(f, s2): print('colegio.html: sección «Personaliza el membrete»')
else: print('AVISO: no encuentro dónde poner la sección en colegio.html')
