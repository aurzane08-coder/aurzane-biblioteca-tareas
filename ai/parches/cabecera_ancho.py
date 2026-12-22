"""Cabecera común sin cortes en portátiles (22/12/2026, revisión completa).
Con «Guardar», «Guardados», «Mi AURZANE» y «Tema» con texto, la barra superior medía unos 1.570 px y se salía por la
derecha en todas las pantallas de ordenador entre 1.280 y 1.900 px: «Mi AURZANE» y el botón del tema quedaban cortados
o fuera de la vista. Arreglo por anchos (solo escritorio; el móvil ya tiene su menú):
  - el subtítulo en español de cada mundo («Mente y tests», «Universidades y carreras»…) se ve siempre (Adrian, 22/12/2026);
  - hasta 1.920 px: «Guardar», «Guardados» y «Tema» se quedan en icono (llevan aria-label y title con su nombre);
  - hasta 1.640 px: el buscador y «Mi AURZANE» también en icono;
  - hasta 1.240 px: los mundos algo más juntos y en una segunda fila, para que nada se salga (tabletas y portátiles pequeños).
Va en aurzane-ds.css y en aurzane-ds.js (se aplica al momento aunque la hoja esté en caché).
Repetible: el bloque marcado se cambia entero. Copia previa en aurzane.com/eliminar/cabecera-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')

ICONO = "width:40px!important;min-width:40px!important;padding:0!important;justify-content:center"
CSS = ("@media (min-width:901px){.az-mundos small{display:block!important}}"   # 22/12/2026, Adrian: el subtítulo en español de cada mundo siempre a la vista
       "@media (min-width:901px) and (max-width:1920px){"
       ".az-cab .az-gd-esta .txt,.az-cab .az-gd-btn .txt,.az-cab .az-tema .txt{display:none}"
       ".az-cab .az-gd-esta,.az-cab .az-gd-btn,.az-cab .az-tema{" + ICONO + "}.az-acc{gap:4px}}"
       "@media (min-width:901px) and (max-width:1640px){.az-buscar{width:36px!important;padding:0!important;justify-content:center}"
       ".az-buscar .txt,.az-buscar kbd{display:none}.az-cuenta .txt{display:none}.az-cuenta{" + ICONO + "}}"
       "@media (min-width:901px) and (max-width:1240px){.az-mundos a{padding:8px 6px!important;gap:5px}.az-mundos small{font-size:10.5px}.az-logo{font-size:17px;padding-right:10px}.az-cab-in{flex-wrap:wrap;row-gap:2px}.az-mundos{order:3;flex:1 1 100%;min-width:0}.az-mundos ul{flex-wrap:wrap;justify-content:flex-start}}")   # 22/12/2026: entre 901 y 1.240 px los mundos pasan a una segunda fila (antes la cabecera se salía por la derecha)
# los botones en icono enseñan su nombre al pasar el ratón
JS_TITULOS = ("function t(){Array.prototype.forEach.call(document.querySelectorAll('.az-acc .az-btn,.az-acc .az-tema'),function(b){"
              "if(!b.title){var n=b.getAttribute('aria-label')||(b.querySelector('.txt')||{}).textContent;if(n)b.title=n.trim();}});}"
              "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){setTimeout(t,50)});else setTimeout(t,50);setTimeout(t,1500);")
INI, FIN = '/*cabecera-ancho:inicio*/', '/*cabecera-ancho:fin*/'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'cabecera-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


def poner(texto, bloque):
    texto = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', texto, flags=re.S)
    return texto.rstrip() + '\n' + INI + bloque + FIN + '\n'


css = os.path.join(pub, 'aurzane-ds.css')
if os.path.exists(css): print('aurzane-ds.css:', guardar(css, poner(open(css, encoding='utf-8').read(), CSS)))
js = os.path.join(pub, 'aurzane-ds.js')
if os.path.exists(js):
    bloque = (";(function () { var s = document.createElement('style'); s.id = 'az-cabecera-ancho'; s.textContent = " + repr(CSS) +
              "; (document.head || document.documentElement).appendChild(s); " + JS_TITULOS + " })();")
    print('aurzane-ds.js:', guardar(js, poner(open(js, encoding='utf-8').read(), bloque)))
