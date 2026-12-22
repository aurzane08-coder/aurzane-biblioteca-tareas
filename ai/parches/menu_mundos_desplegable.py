"""Menú desplegable de cada mundo en la cabecera común (22/12/2026, pedido de Adrian: «la gente no se entera de qué significa cada
mundo y qué tiene»). Al pasar el ratón por MIND, NEXUS, LIVE, LEARN, BUILD u OVP (o al llegar con el teclado) se abre un panel
con una frase que explica el mundo, sus apartados principales (los mismos de su barra propia, LOCAL en aurzane-ds.js) y un botón
para entrar. En móvil no cambia nada: allí ya está el menú lateral con todo.
Va en aurzane-ds.js (el panel se pinta con la cabecera) y su estilo en aurzane-ds.css y en el propio JS (por si la hoja está en caché).
Repetible. Copia previa en aurzane.com/eliminar/menu-mundos-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')

VIEJO = "'</small></a></li>';"
NUEVO = "'</small></a>' + (typeof azPanel === 'function' ? azPanel(x) : '') + '</li>';"
FUNC = r"""/*menu-mundos:inicio*/
  var AZ_DESC = { mind: 'Tests psicológicos, ejercicios guiados y guías de salud mental, con fuentes científicas.',
    nexus: 'Universidades de todo el mundo, qué estudiar, carreras y notas de corte.',
    live: 'Calculadoras de salud y del día a día: peso, embarazo, sueño, agua, calorías.',
    learn: 'Cursos gratis con certificado y material para aprender a tu ritmo.',
    build: 'Calculadoras de dinero y vivienda: hipoteca, sueldo neto, ahorro, jubilación.',
    ovp: 'Orientación vocacional con tests validados e informe, para estudiantes y colegios.' };
  function azPanel(x) {
    var L = LOCAL[x[0]]; if (!L || !L.l) return '';
    var enl = L.l.filter(function (y) { return y[2] !== 'g'; }).slice(0, 8).map(function (y) { return '<li><a href="' + y[1] + '">' + esc(y[0]) + '</a></li>'; }).join('');
    return '<div class="az-mpanel" style="--c:' + COLOR[x[0]] + '" role="group" aria-label="' + x[1] + ': ' + esc(x[2]) + '"><p class="az-mp-t"><b class="notranslate" translate="no">' + x[1] + '</b> ' + esc(x[2]) + '</p>' +
      '<p class="az-mp-d">' + esc(AZ_DESC[x[0]] || '') + '</p><ul class="az-mp-l">' + enl + '</ul>' +
      '<a class="az-mp-ir" href="https://' + x[0] + '.aurzane.com/">Entrar en ' + x[1] + '</a></div>';
  }
/*menu-mundos:fin*/
"""
CSS = (".az-mpanel{display:none}.az-cajon .az-mpanel{display:none!important}"
       "@media (min-width:901px) and (hover:hover){"
       ".az-mundos li{position:relative}"
       ".az-mpanel{display:block;visibility:hidden;opacity:0;transform:translateY(4px);transition:opacity .15s,transform .15s,visibility 0s .15s;"
       "position:absolute;top:calc(100% + 6px);left:-8px;z-index:1000;width:340px;padding:16px 18px 18px;border-radius:14px;"
       "background:var(--az-barra,#12251F);color:var(--az-barra-txt,#ECE8DF);border:1px solid var(--az-linea,rgba(255,255,255,.14));"
       "border-top:3px solid var(--c);box-shadow:0 18px 44px rgba(0,0,0,.38);text-align:left;white-space:normal}"
       ".az-mpanel::before{content:'';position:absolute;left:0;right:0;top:-10px;height:10px}"
       ".az-mundos li:hover>.az-mpanel,.az-mundos li:focus-within>.az-mpanel{visibility:visible;opacity:1;transform:none;transition:opacity .15s,transform .15s}"
       ".az-mundos li:last-child>.az-mpanel,.az-mundos li:nth-last-child(2)>.az-mpanel{left:auto;right:-8px}"
       ".az-mp-t{margin:0 0 4px;font:600 15px/1.3 var(--az-fuente,inherit);color:#fff}.az-mp-t b{color:var(--c);letter-spacing:.06em;margin-right:4px}"
       ".az-mp-d{margin:0 0 12px;font-size:13.5px;line-height:1.5;color:var(--az-barra-dim,#C5CAC8)}"
       ".az-mp-l{display:grid!important;grid-template-columns:1fr 1fr;gap:2px 10px;margin:0 0 12px!important}"
       ".az-cab .az-mp-l a{display:block;padding:7px 8px;border-radius:8px;font-size:13.5px;font-weight:500;letter-spacing:0;color:#ECE8DF!important;"
       "text-decoration:none!important;white-space:normal}"
       ".az-cab .az-mp-l a:hover,.az-cab .az-mp-l a:focus-visible{background:var(--az-barra-2,rgba(255,255,255,.08))}"
       ".az-cab .az-mp-ir{display:inline-flex!important;align-items:center;min-height:40px;padding:0 16px!important;border-radius:999px;"
       "background:var(--c)!important;color:#12251F!important;font-weight:700;font-size:13.5px;letter-spacing:0;text-decoration:none!important}"
       ".az-cab .az-mp-ir:hover{filter:brightness(1.08)}}")
INI, FIN = '/*menu-mundos-css:inicio*/', '/*menu-mundos-css:fin*/'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'menu-mundos-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


def poner(texto, bloque):
    texto = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', texto, flags=re.S)
    return texto.rstrip() + '\n' + INI + bloque + FIN + '\n'


js = os.path.join(pub, 'aurzane-ds.js')
t = open(js, encoding='utf-8').read(); s = t
s = re.sub(r'/\*menu-mundos:inicio\*/.*?/\*menu-mundos:fin\*/\n', '', s, flags=re.S)
if VIEJO in s: s = s.replace(VIEJO, NUEVO, 1)
if NUEVO not in s: sys.exit('no se encontró dónde poner el panel en aurzane-ds.js: no se toca nada')
s = s.replace('  var LOCAL = {', FUNC + '  var LOCAL = {', 1)
s = poner(s, ";(function () { var s = document.createElement('style'); s.id = 'az-menu-mundos'; s.textContent = " + repr(CSS) +
          "; (document.head || document.documentElement).appendChild(s); })();")
print('aurzane-ds.js:', guardar(js, s))
css = os.path.join(pub, 'aurzane-ds.css')
if os.path.exists(css): print('aurzane-ds.css:', guardar(css, poner(open(css, encoding='utf-8').read(), CSS)))
