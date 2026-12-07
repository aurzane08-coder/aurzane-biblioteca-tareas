"""Menú común (07/12/2026, petición de Adrián).
1. «Guías» de MIND lleva a la colección real de guías (mind.aurzane.com/guias/), no a un ancla de la portada.
   En «Conocimiento» se añade «Guías AURZANE» junto a los libros.
2. Enlaces con ancla (#recentSection de LEARN, BUILD, LIVE): la portada pinta los artículos después de cargar y el
   navegador se quedaba a mitad de página; ahora se vuelve a llevar al apartado cuando ya está pintado.
3. Nombres de los mundos: MIND, NEXUS... son marca y no se traducen, pero a quien visita en otro idioma (o traduce la
   página con el botón 🌐) se le enseña debajo qué es cada mundo («Mente y tests», «Universidades y carreras»...),
   y eso sí lo traduce el traductor automático. A todos se les muestra al pasar el ratón.
Repetible (marcadores). Copias previas en aurzane.com/eliminar/menu-mundos-FECHA/."""
import os, sys, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'menu-mundos-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


js = os.path.join(pub, 'aurzane-ds.js')
t = open(js, encoding='utf-8').read()
t = t.replace("['Guías', 'https://mind.aurzane.com/#recentSection']", "['Guías', 'https://mind.aurzane.com/guias/']")
if "['Guías AURZANE'," not in t:
    t = t.replace("['Libros recomendados', 'https://aurzane.com/libros/'],", "['Libros recomendados', 'https://aurzane.com/libros/'], ['Guías AURZANE', 'https://mind.aurzane.com/guias/'],", 1)
VIEJO = """'><i aria-hidden="true"></i><span>' + x[1] + '</span><small>' + x[2] + '</small></a></li>';"""
NUEVO = """' title="' + x[2] + '"><i aria-hidden="true"></i><span class="notranslate" translate="no">' + x[1] + '</span><small>' + x[2] + '</small></a></li>';"""
t = t.replace(VIEJO, NUEVO)
MARCA = '/*menu-mundos-trad*/'
if MARCA not in t:
    extra = MARCA + r""";(function () {
  var d = document, h = d.documentElement;
  function idioma() {
    var m = d.cookie.match(/googtrans=\/[^\/]*\/([a-zA-Z-]+)/);
    if (m) return m[1];
    if (/translated-(ltr|rtl)/.test(h.className)) return 'otro';
    return (navigator.language || 'es').slice(0, 2);
  }
  function marcar() { h.classList.toggle('az-trad', idioma().toLowerCase().indexOf('es') !== 0); }
  marcar();
  try { new MutationObserver(marcar).observe(h, { attributes: true, attributeFilter: ['class', 'lang'] }); } catch (e) {}
  /* ancla de la portada (#recentSection...): volver a llevar al apartado cuando ya se ha pintado */
  function alAncla() {
    if (!location.hash || location.hash.length < 2) return;
    var el = d.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (el) el.scrollIntoView({ block: 'start' });
  }
  window.addEventListener('load', function () { setTimeout(alAncla, 400); setTimeout(alAncla, 1500); });
})();
"""
    t = t.rstrip() + '\n' + extra
M3 = '/*menu-mundos-estilo*/'
if M3 not in t:
    # la hoja aurzane-ds.css va con versión fija en el HTML de cada página (caché de un año): el estilo nuevo se inyecta desde el JS
    t = t.rstrip() + '\n' + M3 + r""";(function () {
  var s = document.createElement('style');
  s.textContent = '.az-trad .az-mundos a{display:inline-grid;grid-template-columns:auto auto;column-gap:7px;row-gap:1px;padding:5px 9px;line-height:1.1}' +
    '.az-trad .az-mundos a i{grid-column:1;grid-row:1}.az-trad .az-mundos a span{grid-column:2;grid-row:1}' +
    '.az-trad .az-mundos small{display:block;grid-column:2;grid-row:2;font-size:10.5px;font-weight:500;letter-spacing:0;text-transform:none;opacity:.85;white-space:nowrap}' +
    '@media (max-width:1180px){.az-trad .az-mundos small{max-width:92px;overflow:hidden;text-overflow:ellipsis}}';
  (document.head || document.documentElement).appendChild(s);
})();
"""
print('aurzane-ds.js:', guardar(js, t))

css = os.path.join(pub, 'aurzane-ds.css')
c = open(css, encoding='utf-8').read()
M2 = '/*menu-mundos-trad*/'
if M2 not in c:
    c = c.rstrip() + '\n' + M2 + ('.az-trad .az-mundos a{display:inline-grid;grid-template-columns:auto auto;column-gap:7px;row-gap:1px;padding:5px 9px;line-height:1.1}'
                               '.az-trad .az-mundos a i{grid-column:1;grid-row:1}.az-trad .az-mundos a span{grid-column:2;grid-row:1}'
                               '.az-trad .az-mundos small{display:block;grid-column:2;grid-row:2;font-size:10.5px;font-weight:500;letter-spacing:0;text-transform:none;opacity:.85;white-space:nowrap}'
                               '@media (max-width:1180px){.az-trad .az-mundos small{max-width:92px;overflow:hidden;text-overflow:ellipsis}}\n')
print('aurzane-ds.css:', guardar(css, c))
