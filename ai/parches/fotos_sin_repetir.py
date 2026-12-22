"""Ninguna foto repetida en la misma página (22/12/2026, revisión completa; regla de Adrian).
La revisión de diseño marcaba fotos repetidas en unas 70 páginas: por ejemplo, en la portada de MIND la misma foto salía en
«Lo más relevante» y en los temas. Muchas de esas fotos las pone el JavaScript de cada página, así que el arreglo va en
aurzane-ds.js (común a los 7 sitios): cuando la página termina de pintarse, si una foto de Unsplash sale dos veces, la
segunda se cambia por otra foto real del mismo tema del banco (banco/fotos_temas.json, por jsDelivr; solo se descarga si
hay repeticiones) o, si no está en el banco, por una del mismo mundo. Fotos reales siempre, nunca generadas.
Repetible: el bloque marcado se cambia entero. Copia previa en aurzane.com/eliminar/fotos-FECHA/."""
import os, sys, re, shutil, datetime
base = os.path.expanduser('~/' + (sys.argv[1] if len(sys.argv) > 1 else 'www')); hoy = datetime.date.today().strftime('%Y%m%d')
pub = os.path.join(base, 'aurzane.com', 'public_html')

JS = r""";(function () {
  var RE = /images\.unsplash\.com\/photo-([0-9a-f]+-[0-9a-f]+)/, datos = null, pedido = null, veces = 0, espera = null;
  var URL = 'https://cdn.jsdelivr.net/gh/aurzane08-coder/aurzane-biblioteca-tareas@main/banco/fotos_temas.json';
  function lista() {
    return Array.prototype.slice.call(document.querySelectorAll('img[src*="images.unsplash.com/photo-"],img[srcset*="images.unsplash.com/photo-"],[style*="images.unsplash.com/photo-"]'))
      .filter(function (e) { return !(e.closest && e.closest('[data-foto-fija],.az-gd')); });
  }
  function idDe(e) { var m = RE.exec((e.tagName === 'IMG' ? (e.getAttribute('src') || e.getAttribute('srcset')) : e.getAttribute('style')) || ''); return m && m[1]; }
  function cambiar() {
    var vistas = {}, rep = [];
    lista().forEach(function (e) { var i = idDe(e); if (!i) return; if (vistas[i]) rep.push([e, i]); else vistas[i] = 1; });
    if (!rep.length) return;
    if (!datos) {
      if (!pedido && window.fetch) pedido = fetch(URL).then(function (r) { return r.json(); }).then(function (j) { datos = j; cambiar(); })['catch'](function () {});
      return;
    }
    var mundo = location.hostname.split('.')[0]; if (['mind', 'nexus', 'live', 'learn', 'build'].indexOf(mundo) < 0) mundo = 'general';
    var tema = {}; Object.keys(datos).forEach(function (t) { datos[t].forEach(function (i) { if (!tema[i]) tema[i] = t; }); });
    // si la foto no está en el banco, se cambia por una tranquila del mismo mundo (paisajes, objetos, sitios), nunca por una de un tema delicado
    var NEUTRO = {mind: ['mind/calma', 'mind/esperanza', 'mind/meditacion', 'general/naturaleza', 'general/luz'], nexus: ['nexus/campus', 'nexus/biblioteca', 'nexus/edificio-historico', 'nexus/ciudad-universitaria'],
      live: ['live/bosque', 'live/descanso', 'live/cocina', 'general/naturaleza'], learn: ['learn/libros', 'learn/lectura', 'learn/apuntes', 'learn/escritura'],
      build: ['build/arquitectura', 'build/ciudad', 'build/pisos', 'general/cielo'], general: ['general/paisaje', 'general/luz', 'general/naturaleza', 'general/cielo', 'general/montana']};
    var delMundo = NEUTRO[mundo].filter(function (k) { return datos[k]; }).reduce(function (a, k) { return a.concat(datos[k]); }, []);
    rep.forEach(function (p) {
      var e = p[0], i = p[1], cand = (tema[i] ? datos[tema[i]] : []).concat(delMundo), n = null;
      for (var k = 0; k < cand.length; k++) if (!vistas[cand[k]]) { n = cand[k]; break; }
      if (!n) return; vistas[n] = 1;
      var f = function (s) { return s ? s.split('photo-' + i).join('photo-' + n) : s; };
      if (e.tagName === 'IMG') {
        if (e.getAttribute('srcset')) e.setAttribute('srcset', f(e.getAttribute('srcset')));
        if (e.getAttribute('src')) e.setAttribute('src', f(e.getAttribute('src')));
        var pic = e.parentNode; if (pic && pic.tagName === 'PICTURE') Array.prototype.forEach.call(pic.querySelectorAll('source'), function (s) { s.setAttribute('srcset', f(s.getAttribute('srcset'))); });
      } else e.setAttribute('style', f(e.getAttribute('style')));
      e.setAttribute('data-foto-cambiada', i);
    });
  }
  function pronto() { if (veces > 25) return; clearTimeout(espera); espera = setTimeout(function () { veces++; cambiar(); }, 400); }
  function iniciar() {
    pronto(); setTimeout(pronto, 2500);
    if (window.MutationObserver && document.body) new MutationObserver(pronto).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})();"""
INI, FIN = '/*fotos-sin-repetir:inicio*/', '/*fotos-sin-repetir:fin*/'


def guardar(ruta, nuevo):
    viejo = open(ruta, encoding='utf-8').read()
    if viejo == nuevo: return False
    copia = os.path.join(base, 'aurzane.com', 'eliminar', 'fotos-' + hoy, os.path.basename(ruta))
    if not os.path.exists(copia): os.makedirs(os.path.dirname(copia), exist_ok=True); shutil.copy2(ruta, copia)
    open(ruta + '.tmp', 'w', encoding='utf-8').write(nuevo); os.replace(ruta + '.tmp', ruta); return True


js = os.path.join(pub, 'aurzane-ds.js')
if os.path.exists(js):
    t = re.sub(re.escape(INI) + r'.*?' + re.escape(FIN) + r'\n?', '', open(js, encoding='utf-8').read(), flags=re.S)
    print('aurzane-ds.js:', guardar(js, t.rstrip() + '\n' + INI + JS + FIN + '\n'))
