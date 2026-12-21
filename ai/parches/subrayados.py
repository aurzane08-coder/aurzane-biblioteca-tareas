"""Subrayados (07/12/2026, Adrian): fuera los enlaces subrayados en listas, tarjetas, tablas, menús y paneles de toda la web.
Solo se subraya un enlace dentro de un párrafo de texto corrido, y con una línea fina y discreta.
En listas y tarjetas el enlace se distingue por el peso y se subraya solo al pasar el ratón o con el teclado.
Va en aurzane-ds.css (para quien la cargue nueva) y en aurzane-ds.js (se aplica al momento aunque la hoja esté en caché).
Repetible: el bloque marcado se cambia entero por la versión nueva. Copia previa en aurzane.com/eliminar/subrayados-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')

CSS = ("main li>a:not([class]),main :is(nav,td,dd,dt,[class*=card],[class*=tarjeta],[class*=lista],[class*=grid],[class*=caja],[class*=panel],[class*=kpi]) a:not([class])"
       "{text-decoration:none!important}"
       "main li>a:not([class]),main :is([class*=card],[class*=tarjeta],[class*=lista],[class*=caja],[class*=panel]) li a:not([class]){font-weight:600}"
       "main li>a:not([class]):is(:hover,:focus-visible),main :is(nav,td,dd,dt,[class*=card],[class*=tarjeta],[class*=lista],[class*=grid],[class*=caja],[class*=panel],[class*=kpi]) a:not([class]):is(:hover,:focus-visible)"
       "{text-decoration:underline!important;text-underline-offset:3px;text-decoration-thickness:1px}"
       "button.az-fallo{text-decoration:none!important}button.az-fallo:is(:hover,:focus-visible){text-decoration:underline!important;text-underline-offset:3px}"
       # botones y campos con la letra de la página (salían en Arial, la del sistema) (20/12/2026)
       "button,input,select,textarea{font-family:inherit}"
       # 21/12/2026: botones con aspecto de enlace (autores en Frases, «Read full abstract» en Research): sin subrayar; subrayado solo al pasar el ratón
       "main button{text-decoration:none!important}main button:is(:hover,:focus-visible){text-decoration:underline!important;text-underline-offset:3px;text-decoration-thickness:1px}"
       # enlaces sin color propio en modo oscuro (salían en el azul por defecto del navegador, ilegible sobre fondo oscuro)
       "[data-tema=oscuro] a:not([class]):not([style*=color]){color:#9FC3FF}"
       "main p>a:not([class]){text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:color-mix(in srgb,currentColor 45%,transparent)}"
       # El botón flotante «⋯» (abajo a la izquierda) no tapa la última línea del pie: hueco al final (13/12/2026)
       ".az-pie{padding-bottom:calc(72px + env(safe-area-inset-bottom,0px))!important}"
       # En el panel de admin el «⋯» tapaba «Cerrar sesión» (abajo a la izquierda): ahí va a la derecha
       "body:has(#logoutBtn) .az-dock{left:auto!important;right:14px!important}"
       "body:has(#logoutBtn) :is(.azp-btn,.azi-btn,.azr-btn){left:auto!important;right:14px!important}"
       "body:has(#logoutBtn) .azp-pop{left:auto!important;right:62px!important}")
INI, FIN = '/*subrayados:inicio*/', '/*subrayados:fin*/'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'subrayados-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


def poner(texto, bloque):
    texto = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', texto, flags=re.S)
    return texto.rstrip() + '\n' + INI + bloque + FIN + '\n'


css = os.path.join(pub, 'aurzane-ds.css')
if os.path.exists(css): print('aurzane-ds.css:', guardar(css, poner(open(css, encoding='utf-8').read(), CSS)))
js = os.path.join(pub, 'aurzane-ds.js')
if os.path.exists(js):
    bloque = ";(function () { var s = document.createElement('style'); s.id = 'az-subrayados'; s.textContent = " + repr(CSS) + \
             "; (document.head || document.documentElement).appendChild(s); })();"
    print('aurzane-ds.js:', guardar(js, poner(open(js, encoding='utf-8').read(), bloque)))
