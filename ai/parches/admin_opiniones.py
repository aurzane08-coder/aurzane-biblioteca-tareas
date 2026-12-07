"""Pestaña «Opiniones» en aurzane.com/admin.html (07/12/2026, comunidad AURZANE).
Revisión de las opiniones de universidades que la moderación automática o la IA dejaron en revisión, o que tienen denuncias:
publicar o retirar con un clic. También la lista de palabras que no se publican (añadir o quitar).
Datos: funciones admin_opiniones / admin_moderar_opinion y tabla palabras_bloqueadas (comunidad/opiniones.sql), solo para es_admin().
Se aplica en el servidor sobre el admin.html vivo y es repetible. Copia previa en aurzane.com/eliminar/admin-opiniones-FECHA/."""
import os, re, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
f = os.path.join(base, 'aurzane.com', 'public_html', 'admin.html')
s = open(f, encoding='utf-8').read(); t = s

NAV = '''      <div class="nav-item" data-page="opiniones">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/><path d="M8 9h8M8 13h5"/></svg>
        <span class="nav-label">Opiniones</span>
        <span class="nav-badge" id="opBadge" style="display:none;"></span>
      </div>
'''
PAGE = '''    <!-- OPINIONES (admin_opiniones) -->
    <div class="page" id="page-opiniones">
      <div class="page-head"><h2>Opiniones</h2><p>Opiniones de universidades escritas en la app. Las que la moderación automática, la IA o las denuncias dejaron ocultas esperan aquí tu decisión. Nunca se muestra quién las escribió.</p></div>
      <div class="op-filtros" role="tablist">
        <button class="op-f activo" data-op-f="revision" role="tab">En revisión</button>
        <button class="op-f" data-op-f="publicada" role="tab">Publicadas</button>
        <button class="op-f" data-op-f="retirada" role="tab">Retiradas</button>
        <button class="btn-ghost" style="width:auto;margin-left:auto;" id="opRecargar">Actualizar</button>
      </div>
      <div id="opLista" class="op-lista"><p class="op-vacio">Cargando…</p></div>
      <div class="panel" style="margin-top:22px">
        <div class="panel-head"><h3>Palabras que no se publican</h3><small class="op-sub">«Bloquear»: no se guarda. «Revisar»: se guarda oculta hasta que la revises.</small></div>
        <div class="op-nueva"><input id="opPalabra" placeholder="Palabra o frase" maxlength="60" aria-label="Palabra o frase">
          <select id="opNivel" aria-label="Qué hacer"><option value="bloquear">Bloquear</option><option value="revisar">Revisar</option></select>
          <button class="btn-mini" id="opAnadir">Añadir</button></div>
        <div id="opPalabras" class="op-palabras"></div>
      </div>
    </div>
'''
SCRIPT = r'''<style id="azOpiniones">
.op-filtros{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:16px}
.op-f{background:transparent;border:1px solid var(--line);color:var(--silver);border-radius:20px;padding:7px 14px;cursor:pointer;font:inherit;font-size:.84rem}
.op-f.activo{background:var(--gold);color:var(--navy);border-color:var(--gold);font-weight:600}
.op-lista{display:grid;gap:12px}
.op-c{background:var(--navy-2);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.op-c header{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin-bottom:6px}
.op-c header b{color:var(--gold-light);font-size:.95rem}.op-c header small{color:var(--silver-dim);font-size:.76rem}
.op-est{color:var(--gold);letter-spacing:1px}
.op-c p{margin:6px 0 10px;line-height:1.55;white-space:pre-wrap;word-break:break-word}
.op-motivo{font-size:.78rem;color:#E8B4A0;margin-bottom:8px}
.op-acc{display:flex;gap:8px;flex-wrap:wrap}
.op-acc button{border-radius:10px;padding:7px 14px;cursor:pointer;font:inherit;font-size:.82rem;border:1px solid var(--line);background:transparent;color:var(--bone)}
.op-acc .pub{background:rgba(143,175,95,.18);border-color:rgba(143,175,95,.45);color:#CFE3B5}
.op-acc .ret{background:rgba(200,90,70,.15);border-color:rgba(200,90,70,.45);color:#F0C2B6}
.op-vacio{color:var(--silver-dim);padding:18px 4px}
.op-sub{color:var(--silver-dim);font-size:.76rem}
.op-nueva{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 14px}
.op-nueva input,.op-nueva select{background:var(--navy);border:1px solid var(--line);color:var(--bone);border-radius:10px;padding:8px 10px;font:inherit}
.op-palabras{display:flex;flex-wrap:wrap;gap:6px}
.op-pal{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:14px;padding:3px 4px 3px 10px;font-size:.78rem}
.op-pal.revisar{border-style:dashed}
.op-pal button{background:transparent;border:0;color:var(--silver-dim);cursor:pointer;font-size:1rem;line-height:1;padding:2px 6px;border-radius:10px}
.op-pal button:hover{color:#F0C2B6}
#opBadge{margin-left:auto;background:var(--gold);color:var(--navy);border-radius:10px;font-size:.68rem;font-weight:700;padding:1px 7px;line-height:1.5}
</style>
<script>
/* Opiniones (admin_opiniones, 07/12/2026) */
(function(){
  var $ = function(id){ return document.getElementById(id); };
  var E = function(x){ return String(x == null ? '' : x).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); };
  var REL = { estudiante:'Estudiante actual', egresado:'Egresado/a', futuro:'Futuro estudiante', familia:'Familia' };
  var MOT = { 'datos_personales':'Datos personales', 'denuncias':'Denunciada por usuarios', 'revisar:palabra':'Palabra dudosa', 'revisar:mayusculas':'Escrita en mayúsculas',
              'revisar:repeticion':'Caracteres repetidos', 'revisar:repetida':'Texto repetido de otra opinión' };
  var filtro = 'revision', ocupado = false;
  function sb(){ return window.__aurzaneSb; }
  function aviso(m, malo){
    if(typeof window.showToast === 'function'){ window.showToast(m, malo ? 'error' : 'success'); return; }
    var x = $('toast'); if(!x) return; x.textContent = m; x.className = 'toast show ' + (malo ? 'error' : 'success'); setTimeout(function(){ x.classList.remove('show'); }, 3500);
  }
  async function cargar(){
    if(!sb() || ocupado) return; ocupado = true;
    $('opLista').innerHTML = '<p class="op-vacio">Cargando…</p>';
    var r = await sb().rpc('admin_opiniones', { p_estado: filtro, p_limite: 200 });
    ocupado = false;
    if(r.error){ $('opLista').innerHTML = '<p class="op-vacio">' + (/admin_opiniones|does not exist|404/.test(r.error.message || '') ? 'Las opiniones aún no están activadas en la base de datos.' : 'No se pudieron cargar las opiniones. Vuelve a intentarlo.') + '</p>'; return; }
    pintar(r.data || []);
    if(filtro === 'revision'){ var b = $('opBadge'); if(b){ b.textContent = (r.data || []).length; b.style.display = (r.data || []).length ? '' : 'none'; } }
    palabras();
  }
  function motivo(m){ if(!m) return ''; if(m.indexOf('ia: ') === 0) return 'La IA lo marcó: ' + m.slice(4); return MOT[m] || m; }
  function pintar(l){
    if(!l.length){ $('opLista').innerHTML = '<p class="op-vacio">' + (filtro === 'revision' ? 'No hay opiniones esperando revisión.' : 'No hay opiniones en este estado.') + '</p>'; return; }
    $('opLista').innerHTML = l.map(function(o){
      var est = '★★★★★'.slice(0, o.general) + '☆☆☆☆☆'.slice(0, 5 - o.general);
      return '<article class="op-c" data-id="' + E(o.id) + '"><header><b>' + E(o.uni) + '</b><small>' + E(String(o.iso).toUpperCase()) + ' · ' + E(REL[o.relacion] || o.relacion) + (o.anio ? ' · ' + E(o.anio) : '') +
        ' · ' + E(new Date(o.creada).toLocaleString('es-ES')) + (o.utiles ? ' · ' + E(o.utiles) + ' útil' : '') + '</small><span class="op-est" aria-label="' + o.general + ' de 5">' + est + '</span></header>' +
        (o.motivo ? '<div class="op-motivo">' + E(motivo(o.motivo)) + '</div>' : '') +
        (o.denuncias ? '<div class="op-motivo">' + E(o.denuncias) + ' denuncia(s): ' + E(o.detalle_denuncias || '') + '</div>' : '') +
        '<p>' + E(o.texto) + '</p><div class="op-acc">' +
        (o.estado !== 'publicada' ? '<button class="pub" data-op-a="publicada">Publicar</button>' : '') +
        (o.estado !== 'retirada' ? '<button class="ret" data-op-a="retirada">Retirar</button>' : '') +
        '</div></article>';
    }).join('');
  }
  async function moderar(id, estado, boton){
    boton.disabled = true;
    var r = await sb().rpc('admin_moderar_opinion', { p_id: id, p_estado: estado, p_motivo: estado === 'retirada' ? 'retirada por la administración' : null });
    if(r.error){ boton.disabled = false; aviso('No se pudo guardar. Vuelve a intentarlo.', true); return; }
    aviso(estado === 'publicada' ? 'Opinión publicada' : 'Opinión retirada');
    var c = boton.closest('.op-c'); if(c) c.remove();
    if(!$('opLista').querySelector('.op-c')) pintar([]);
    if(filtro === 'revision'){ var b = $('opBadge'), n = Math.max(0, (+b.textContent || 1) - 1); b.textContent = n; b.style.display = n ? '' : 'none'; }
  }
  async function palabras(){
    var r = await sb().from('palabras_bloqueadas').select('palabra,nivel').order('palabra');
    if(r.error){ $('opPalabras').innerHTML = ''; return; }
    $('opPalabras').innerHTML = (r.data || []).map(function(p){ return '<span class="op-pal ' + E(p.nivel) + '" title="' + (p.nivel === 'bloquear' ? 'Bloquear' : 'Revisar') + '">' + E(p.palabra) + '<button data-op-q="' + E(p.palabra) + '" aria-label="Quitar ' + E(p.palabra) + '">×</button></span>'; }).join('');
  }
  async function anadir(){
    var w = ($('opPalabra').value || '').trim().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
    if(w.length < 2){ aviso('Escribe una palabra de al menos 2 letras.', true); return; }
    var r = await sb().from('palabras_bloqueadas').upsert({ palabra: w, nivel: $('opNivel').value });
    if(r.error){ aviso('No se pudo añadir.', true); return; }
    $('opPalabra').value = ''; aviso('Añadida: ' + w); palabras();
  }
  document.addEventListener('click', function(ev){
    var f = ev.target.closest('[data-op-f]');
    if(f){ document.querySelectorAll('.op-f').forEach(function(x){ x.classList.toggle('activo', x === f); }); filtro = f.dataset.opF; cargar(); return; }
    var a = ev.target.closest('[data-op-a]');
    if(a){ moderar(a.closest('.op-c').dataset.id, a.dataset.opA, a); return; }
    var q = ev.target.closest('[data-op-q]');
    if(q){ sb().from('palabras_bloqueadas').delete().eq('palabra', q.dataset.opQ).then(function(r){ if(r.error) aviso('No se pudo quitar.', true); else palabras(); }); return; }
    if(ev.target.id === 'opAnadir') anadir();
    if(ev.target.id === 'opRecargar') cargar();
  });
  var p = $('opPalabra'); if(p) p.addEventListener('keydown', function(ev){ if(ev.key === 'Enter') anadir(); });
  var nav = document.querySelector('.nav-item[data-page="opiniones"]'); if(nav) nav.addEventListener('click', cargar);
  // el contador de «en revisión» se ve en el menú aunque no se abra la pestaña
  setTimeout(function(){ if(sb()) sb().rpc('admin_opiniones', { p_estado: 'revision', p_limite: 200 }).then(function(r){ var b = $('opBadge'); if(b && !r.error && (r.data || []).length){ b.textContent = r.data.length; b.style.display = ''; } }); }, 3000);
  if(location.hash === '#opiniones') setTimeout(cargar, 2500);
})();
</script>
'''
if 'data-page="opiniones"' not in t:
    ancla = '      <div class="nav-item" data-page="usuarios">'
    if ancla in t: t = t.replace(ancla, NAV + ancla, 1)
if 'id="page-opiniones"' not in t and '    <!-- USUARIOS -->' in t:
    t = t.replace('    <!-- USUARIOS -->', PAGE + '    <!-- USUARIOS -->', 1)
t = t.replace("['NEXUS y contenido', ['universidades','patrocinios','contenido']]", "['NEXUS y contenido', ['universidades','opiniones','patrocinios','contenido']]")
t = re.sub(r'<style id="azOpiniones">.*?</style>\n<script>\n/\* Opiniones \(admin_opiniones.*?</script>\n', '', t, flags=re.S)
if '</body>' in t:
    i = t.rindex('</body>'); t = t[:i] + SCRIPT + t[i:]
if t != s:
    c = os.path.join(base, 'aurzane.com', 'eliminar', 'admin-opiniones-' + hoy); os.makedirs(c, exist_ok=True)
    if not os.path.exists(os.path.join(c, 'admin.html')): shutil.copy2(f, c)
    open(f + '.tmp', 'w', encoding='utf-8').write(t); os.replace(f + '.tmp', f)
    print('::notice::admin.html con la pestaña Opiniones')
else:
    print('admin.html ya tenía Opiniones')
