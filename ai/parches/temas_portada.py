"""Páginas de temas (aurzane.com/temas/<tema>/) a todo el ancho y con foto (22/12/2026, revisión completa).
La cabecera de cada tema era texto solo sobre fondo liso (sección plana) y, con 1 o 2 artículos, la rejilla de 3 columnas dejaba
un hueco vacío a la derecha. Ahora:
  - la cabecera lleva una foto real del mundo del tema (banco de AURZANE, por jsDelivr) con la capa verde de la marca y el texto claro;
    la foto se elige por el nombre del tema y nunca repite otra de la página;
  - las rejillas ocupan todo el ancho aunque tengan solo 1 o 2 tarjetas.
Va en aurzane-ds.js y solo actúa en /temas/<tema>/. Repetible: el bloque marcado se cambia entero.
Copia previa en aurzane.com/eliminar/temas-portada-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')

CSS = ("main.article.wrap .tema-grid.tema-grid:not(:has(>:nth-child(3))),.tema-grid.tema-grid:not(:has(>:nth-child(3))){grid-template-columns:repeat(auto-fit,minmax(300px,1fr))!important}"
       ".tema-hero.az-th-foto{position:relative;overflow:hidden;border-radius:20px;padding:56px 48px!important;margin-top:12px;color:#F3EFE6;"
       "background:#12251F center/cover no-repeat}"
       ".tema-hero.az-th-foto::before{content:'';position:absolute;inset:0;background:linear-gradient(100deg,rgba(15,36,29,.95) 0%,rgba(15,36,29,.78) 45%,rgba(15,36,29,.45) 100%)}"
       ".tema-hero.az-th-foto>*{position:relative;color:inherit!important;max-width:760px}"
       ".tema-hero.az-th-foto .az-th-cred{position:absolute;right:16px;bottom:10px;font-size:11px;opacity:.75;max-width:none}"
       "@media (max-width:700px){.tema-hero.az-th-foto{padding:36px 22px!important;border-radius:14px}}")
JS = r""";(function () {
  if (!/^\/temas\/[^/]+\/?$/.test(location.pathname)) return;
  var URL = 'https://cdn.jsdelivr.net/gh/aurzane08-coder/aurzane-biblioteca-tareas@main/banco/fotos_temas.json';
  var NEUTRO = {mind: ['mind/calma', 'mind/esperanza', 'mind/meditacion'], nexus: ['nexus/campus', 'nexus/biblioteca', 'nexus/estudiantes'],
    live: ['live/bosque', 'live/alimentacion', 'live/descanso', 'live/correr'], learn: ['learn/libros', 'learn/estudiar', 'learn/lectura'],
    build: ['build/arquitectura', 'build/vivienda', 'build/ahorro'], general: ['general/paisaje', 'general/luz', 'general/naturaleza']};
  function poner() {
    var h = document.querySelector('.tema-hero'); if (!h || h.classList.contains('az-th-foto') || !window.fetch) return;
    var txt = (h.textContent || '').toUpperCase(), mundo = 'general';
    ['MIND', 'NEXUS', 'LIVE', 'LEARN', 'BUILD'].forEach(function (m) { if (mundo === 'general' && txt.indexOf(m) >= 0) mundo = m.toLowerCase(); });
    fetch(URL).then(function (r) { return r.json(); }).then(function (d) {
      var usadas = {}; Array.prototype.forEach.call(document.querySelectorAll('img'), function (i) { var m = /photo-([0-9a-f]+-[0-9a-f]+)/.exec(i.getAttribute('src') || ''); if (m) usadas[m[1]] = 1; });
      var lista = NEUTRO[mundo].filter(function (k) { return d[k]; }).reduce(function (a, k) { return a.concat(d[k].slice(0, 30)); }, []);
      if (!lista.length) return;
      var slug = location.pathname.split('/')[2] || '', n = 0; for (var i = 0; i < slug.length; i++) n = (n * 31 + slug.charCodeAt(i)) % 100003;
      for (var k = 0; k < lista.length; k++) { var id = lista[(n + k) % lista.length]; if (!usadas[id]) break; }
      h.style.backgroundImage = 'url(https://images.unsplash.com/photo-' + id + '?w=1600&q=70&auto=format&fit=crop)';
      h.classList.add('az-th-foto');
      var c = document.createElement('span'); c.className = 'az-th-cred'; c.textContent = 'Foto: Unsplash'; h.appendChild(c);
    })['catch'](function () {});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', poner); else poner();
})();"""
INI, FIN = '/*temas-portada:inicio*/', '/*temas-portada:fin*/'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'temas-portada-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


def poner(texto, bloque):
    texto = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', texto, flags=re.S)
    return texto.rstrip() + '\n' + INI + bloque + FIN + '\n'


js = os.path.join(pub, 'aurzane-ds.js')
print('aurzane-ds.js:', guardar(js, poner(open(js, encoding='utf-8').read(),
      ";(function () { var s = document.createElement('style'); s.id = 'az-temas-portada'; s.textContent = " + repr(CSS) +
      "; (document.head || document.documentElement).appendChild(s); })();" + JS)))
css = os.path.join(pub, 'aurzane-ds.css')
if os.path.exists(css): print('aurzane-ds.css:', guardar(css, poner(open(css, encoding='utf-8').read(), CSS)))
