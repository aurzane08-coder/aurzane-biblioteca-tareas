"""Detalles pendientes de la revisión completa (22/12/2026, Adrian: «también hay que solucionarlos»):
  1. «Suscríbete en YouTube» (bloque «Vídeo del día» de las portadas) era un enlace subrayado suelto: ahora es un botón rojo de YouTube.
  2. «Publicidad · Udemy» (aviso de enlace de afiliado en LEARN y otras páginas) salía subrayado: ahora sin subrayado, se subraya al pasar el ratón.
  3. En modo oscuro, la frase de cada bloque de la biblioteca («Cada tema en una sola página…», .bloque-desc) tenía poco contraste (3,6:1): ahora 7:1.
  4. La página de error 404 salía en español también en las direcciones en inglés (/en/…): ahora se traduce sola al inglés allí,
     y su bloque «Por dónde seguir» deja de ser plano (fondo teñido y tarjetas con franja de color).
1-3 van en aurzane-ds.js y aurzane-ds.css (los 7 sitios); 4 va en el 404.html de cada sitio.
Repetible: los bloques marcados se cambian enteros. Copias previas en aurzane.com/eliminar/detalles-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
SITIOS = ['aurzane.com', 'mind.aurzane.com', 'nexus.aurzane.com', 'live.aurzane.com', 'learn.aurzane.com', 'build.aurzane.com', 'ovp.aurzane.com']
pub = os.path.join(base, 'aurzane.com', 'public_html')

CSS = (".az-video-dia a[href*='youtube.com']{display:inline-flex;align-items:center;gap:8px;min-height:42px;padding:0 18px;border-radius:999px;"
       "background:#C4302B;color:#fff!important;font-weight:700;text-decoration:none!important}"
       ".az-video-dia a[href*='youtube.com']:hover{background:#A82721}"
       ".az-video-dia a[href*='youtube.com']:focus-visible{outline:3px solid #F2C14E;outline-offset:3px}"
       ".az-socio a{text-decoration:none!important}.az-socio a:hover{text-decoration:underline!important}"
       "html[data-tema='oscuro'] .bloque-desc{color:#C9CCC7!important}")
INI, FIN = '/*detalles-revision:inicio*/', '/*detalles-revision:fin*/'

# 404 en inglés en /en/ y bloque «Por dónde seguir» con color
E404 = r"""<!--az-404-en--><style>
main .w{background:color-mix(in srgb,#A9C6F5 10%,transparent);border-top:5px solid #A9C6F5;border-radius:18px;padding:28px 28px 22px!important}
main .w .g a{border-left:4px solid #A9C6F5!important}
main .w .g a:nth-child(2){border-left-color:#C9B2F7!important}main .w .g a:nth-child(3){border-left-color:#F5A05A!important}
main .w .g a:nth-child(4){border-left-color:#E8DFC9!important}main .w .g a:nth-child(5){border-left-color:#F2D06B!important}
main .w .g a:nth-child(6){border-left-color:#7FD1B0!important}</style>
<script>(function(){if(!/^\/en(\/|$)/.test(location.pathname))return;var T={'Página no encontrada':'Page not found','Esta página no existe':'This page does not exist',
'La dirección puede estar mal escrita o el contenido ha cambiado de sitio. Usa el buscador de arriba o empieza por uno de estos caminos.':'The address may be misspelled or the content may have moved. Use the search above or start with one of these.',
'Por dónde seguir':'Where to go next','Tests psicológicos':'Psychology tests','Ansiedad, personalidad, autoestima y más, con resultado al momento':'Anxiety, personality, self-esteem and more, with instant results',
'Orientación vocacional':'Career guidance','Descubre qué estudiar, con informe profesional':'Find out what to study, with a professional report',
'Universidades y carreras':'Universities and degrees','Fichas por país y ciudad, con notas de corte':'Profiles by country and city, with admission data',
'Biblioteca':'Library','Libros de psicología y educación para leer gratis':'Free psychology and education books','Cursos':'Courses','Aprende con certificado':'Learn with a certificate',
'Calculadoras':'Calculators','Herramientas para el día a día':'Everyday tools','Volver a la portada de AURZANE':'Back to the AURZANE home page','Avisar de un enlace roto':'Report a broken link'};
function t(){document.documentElement.lang='en';document.title=document.title.replace('Página no encontrada','Page not found');
var w=document.createTreeWalker(document.querySelector('main')||document.body,4),n;while((n=w.nextNode())){var k=n.nodeValue.trim();if(T[k])n.nodeValue=n.nodeValue.replace(k,T[k]);}
var h=document.querySelector('header.h');if(h){var w2=document.createTreeWalker(h,4);while((n=w2.nextNode())){var k2=n.nodeValue.trim();if(T[k2])n.nodeValue=n.nodeValue.replace(k2,T[k2]);}}}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',t);else t();})();</script><!--/az-404-en-->"""


def guardar(ruta, nuevo, nombre):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'detalles-' + hoy, nombre)
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


def poner(texto, bloque, ini=INI, fin=FIN):
    texto = re.sub(re.escape(ini) + r'.*?' + re.escape(fin) + r'\n?', '', texto, flags=re.S)
    return texto.rstrip() + '\n' + ini + bloque + fin + '\n'


js = os.path.join(pub, 'aurzane-ds.js')
print('aurzane-ds.js:', guardar(js, poner(open(js, encoding='utf-8').read(),
      ";(function () { var s = document.createElement('style'); s.id = 'az-detalles-revision'; s.textContent = " + repr(CSS) +
      "; (document.head || document.documentElement).appendChild(s); })();"), 'aurzane-ds.js'))
css = os.path.join(pub, 'aurzane-ds.css')
if os.path.exists(css): print('aurzane-ds.css:', guardar(css, poner(open(css, encoding='utf-8').read(), CSS), 'aurzane-ds.css'))

for s in SITIOS:
    f = os.path.join(base, s, 'public_html', '404.html')
    if not os.path.isfile(f): print('sin 404:', s); continue
    t = open(f, encoding='utf-8').read()
    t2 = re.sub(r'<!--az-404-en-->.*?<!--/az-404-en-->\n?', '', t, flags=re.S)
    t2 = t2.replace('</body>', E404 + '\n</body>', 1) if '</body>' in t2 else t2 + E404
    print('404', s, guardar(f, t2, s + '__404.html'))
