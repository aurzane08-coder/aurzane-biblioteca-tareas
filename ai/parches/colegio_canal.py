"""Canal del colegio (07/12/2026): el DECE publica avisos, charlas, ferias, becas y plazos para sus estudiantes y responde
sus preguntas desde su panel (colegio.html). Los estudiantes lo ven en su portal (portal.html, «Mi colegio»).
Datos y permisos: ovp-panel/canal.sql. Aspecto y lógica: canal.css y canal.js (se suben a ovp.aurzane.com antes de este parche).
Repetible (marcadores). Copia previa en ovp.aurzane.com/eliminar/canal-FECHA/."""
import os, sys, re, shutil, datetime, hashlib
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'ovp.aurzane.com', 'public_html')


def huella(n):
    p = os.path.join(pub, n)
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else None


HC, HJ = huella('canal.css'), huella('canal.js')
if not HC or not HJ:
    print('AVISO: faltan canal.css o canal.js en ovp.aurzane.com; no toco las páginas'); sys.exit(0)


def etiquetas(s, despues_de):
    """Pone (o actualiza la versión de) canal.css y canal.js."""
    css = '<link rel="stylesheet" href="canal.css?v=' + HC + '">'
    js = '<script src="canal.js?v=' + HJ + '"></script>'
    if 'canal.css?v=' in s: s = re.sub(r'<link rel="stylesheet" href="canal\.css\?v=[^"]*">', css, s)
    else: s = s.replace('</head>', css + '\n</head>', 1)
    if 'canal.js?v=' in s: s = re.sub(r'<script src="canal\.js\?v=[^"]*"></script>', js, s)
    else:
        m = re.search(despues_de, s)
        if not m: print('AVISO: no encuentro dónde cargar canal.js'); return s
        s = s[:m.end()] + '\n' + js + s[m.end():]
    return s


def guardar(nombre, s, s0, que):
    f = os.path.join(pub, nombre)
    if s == s0: print(nombre, 'sin cambios'); return
    copia = os.path.join(base, 'ovp.aurzane.com', 'eliminar', 'canal-' + hoy, nombre)
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(f, copia)
    open(f, 'w', encoding='utf-8').write(s); print(nombre + ':', que)


def rep(s, ant, nuevo, marca, aviso):
    if marca in s: return s
    if ant not in s: print('AVISO:', aviso); return s
    return s.replace(ant, nuevo, 1)


# ================= colegio.html (DECE) =================
f = os.path.join(pub, 'colegio.html'); s = open(f, encoding='utf-8').read(); s0 = s
s = etiquetas(s, r'<script src="informe-export\.js[^"]*"></script>')

BLOQUE = '''<!-- canal: caja -->
    <section class="caja" aria-label="Canal del colegio" id="cajaCanal" style="padding:0;overflow:hidden">
      <div id="canalCol"></div>
    </section>
<!-- /canal: caja -->'''
if '<!-- canal: caja -->' in s:   # versión anterior: se cambia por la nueva (portada con foto dentro del canal)
    s = re.sub(r'<!-- canal: caja -->.*?<!-- /canal: caja -->', lambda m: BLOQUE, s, count=1, flags=re.S)
else:
    s = rep(s, '    <section class="caja" aria-labelledby="tEst">', BLOQUE + '\n    <section class="caja" aria-labelledby="tEst">', '<!-- canal: caja -->', 'no encuentro la caja «Tus estudiantes» en colegio.html')
s = rep(s, '</main>', '</main>\n<div id="canalToast" class="cn-toast" role="status" aria-live="polite"></div>', 'id="canalToast"', 'no encuentro </main> en colegio.html')

ANT = '      pintar(); colegios(); intereses(id);\n'
NUEVO = '''      pintar(); colegios(); intereses(id);
      canal(Object.keys(cursos).sort());   /* canal-dece */
'''
s = rep(s, ANT, NUEVO, '/* canal-dece */', 'no encuentro dónde abrir el canal en colegio.html')

ANT2 = '    // Alta de colegios y accesos: solo en el admin'
NUEVO2 = '''    /* canal-dece: publicaciones y preguntas de estudiantes (canal.js) */
    var canalT;
    function canalAviso(m, tipo) { var t = $('canalToast'); if (!t) return; t.textContent = m; t.className = 'cn-toast ver' + (tipo === 'error' ? ' err' : ''); clearTimeout(canalT); canalT = setTimeout(function () { t.className = 'cn-toast'; }, 3600); }
    function canal(cursos) {
      if (!window.AurzaneCanal || !col) { $('cajaCanal').hidden = true; return; }
      $('cajaCanal').hidden = false;
      AurzaneCanal.dece({ sb: sb, el: $('canalCol'), col: col, cursos: cursos, toast: canalAviso,
        alPendientes: function (n) { var b = $('canalPend'); if (!b) return; b.hidden = !n; b.textContent = n ? n + (n === 1 ? ' pregunta' : ' preguntas') : ''; } });
      if (location.hash === '#canal') setTimeout(function () { $('cajaCanal').scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 300);
    }

    // Alta de colegios y accesos: solo en el admin'''
s = re.sub(r'    /\* canal-dece: publicaciones.*?\n(?=    // Alta de colegios)', '', s, count=1, flags=re.S)   # versión anterior fuera
s = rep(s, ANT2, NUEVO2, 'function canal(cursos)', 'no encuentro dónde definir el canal en colegio.html')
guardar('colegio.html', s, s0, 'canal del colegio en el panel')

# ================= portal.html (estudiantes) =================
f = os.path.join(pub, 'portal.html'); s = open(f, encoding='utf-8').read(); s0 = s
s = etiquetas(s, r'<script src="informe-export\.js[^"]*"></script>')

NAV_ANT = '''      <div class="nav-item" data-page="cuenta" role="link" tabindex="0">'''
NAV = '''      <div class="nav-item" data-page="colegio" role="link" tabindex="0" id="navColegio" style="display:none">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M3 11l18-8v18L3 13z"/><path d="M7 12v5a2 2 0 004 0v-3"/></svg>
        <span class="nav-label">Mi colegio</span>
        <span class="nav-badge" id="navColegioBadge" style="display:none;"></span>
      </div>
''' + NAV_ANT
s = rep(s, NAV_ANT, NAV, 'id="navColegio"', 'no encuentro el menú «Mi cuenta» en portal.html')

PAG_ANT = '      <!-- MI CUENTA -->'
PAG = '''      <!-- MI COLEGIO (canal) -->
      <div class="page" id="page-colegio"><div id="ovCanal"></div></div>

''' + PAG_ANT
s = rep(s, PAG_ANT, PAG, 'id="page-colegio"', 'no encuentro la página «Mi cuenta» en portal.html')

TIRA_ANT = '        <section class="ov-hero" aria-labelledby="ovHola">'
TIRA = '        <div id="ovCanalTira" style="display:none"></div>\n' + TIRA_ANT
s = rep(s, TIRA_ANT, TIRA, 'id="ovCanalTira"', 'no encuentro «Tu recorrido» en portal.html')

s = rep(s, "estudiar:'Dónde estudiar', cuenta:'Mi cuenta' };", "estudiar:'Dónde estudiar', colegio:'Mi colegio', cuenta:'Mi cuenta' };", "colegio:'Mi colegio'", 'no encuentro los nombres de página en portal.html')

GO_ANT = "    if(key === 'estudiar') pintarEstudiar();\n"
GO = GO_ANT + "    if(window.__canal){ if(key === 'colegio') window.__canal.abrir(); else window.__canal.cerrar(); }   /* canal-portal */\n"
s = rep(s, GO_ANT, GO, "/* canal-portal */", 'no encuentro goToPage en portal.html')

PASO_ANT = "      ['nav móvil', () => renderMobileNav()],"
PASO = "      ['canal del colegio', () => iniciarCanal()],\n" + PASO_ANT
s = rep(s, PASO_ANT, PASO, "['canal del colegio'", 'no encuentro los pasos de pintado en portal.html')

FN_ANT = '  /* ---------- Compartir el informe con el colegio (lo decide el estudiante) ---------- */'
FN = '''  /* ---------- Canal del colegio (canal.js): avisos, charlas, ferias, becas y plazos de su DECE ---------- */
  async function iniciarCanal(){
    if(!window.AurzaneCanal) return;
    if(!window.__canal){
      window.__canal = AurzaneCanal.estudiante({ sb, el: document.getElementById('ovCanal'), nav: document.getElementById('navColegio'),
        badge: document.getElementById('navColegioBadge'), tira: document.getElementById('ovCanalTira'), toast: showToast,
        irA: () => goToPage('colegio'), alCambiar: () => { try{ renderMobileNav(); }catch(e){} } });
    } else await window.__canal.refrescar();
    await window.__canal.listo;
    if(location.hash === '#colegio' && document.getElementById('navColegio').style.display !== 'none'){
      try{ history.replaceState(null, '', location.pathname + location.search); }catch(e){}
      goToPage('colegio');
    }
  }

''' + FN_ANT
s = rep(s, FN_ANT, FN, 'async function iniciarCanal()', 'no encuentro dónde definir el canal en portal.html')
guardar('portal.html', s, s0, '«Mi colegio» con el canal del colegio')
