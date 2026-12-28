/* AURZANE orden (pedido de Adrián, 02/12/2026): menos ruido visual en todos los mundos.
   - Textos largos y secundarios (guías al final de tests y calculadoras, guías de cada universidad): se ve el comienzo y «Seguir leyendo».
   - Listas muy largas (novedades, mapa del sitio, frases, biblioteca de recientes, listas sencillas de muchos enlaces): se ven las primeras y «Ver más».
   - Novedades: los días anteriores a ayer quedan plegados bajo su fecha.
   Todo el contenido sigue en la página (buscadores y lectores de pantalla lo leen igual). Si la página filtra o vuelve a pintar
   una lista, se suelta todo para no esconder resultados. Se inyecta al final de aurzane-ds.js (diseno/v4_aplicar.js). */
(function (w, d) {
  'use strict';
  if (w.AurzaneOrden) return;
  var L = (d.documentElement.lang || 'es').slice(0, 2);
  var T = {
    es: { filtrar: 'Filtrar', ocultarF: 'Ocultar filtros', mas: 'Ver más', todas: 'Ver todo', menos: 'Mostrar menos', seguir: 'Seguir leyendo', quedan: function (n) { return '(' + n + ' más)'; } },
    en: { filtrar: 'Filter', ocultarF: 'Hide filters', mas: 'Show more', todas: 'Show all', menos: 'Show less', seguir: 'Keep reading', quedan: function (n) { return '(' + n + ' more)'; } },
    pt: { filtrar: 'Filtrar', ocultarF: 'Ocultar filtros', mas: 'Ver mais', todas: 'Ver todo', menos: 'Mostrar menos', seguir: 'Continuar lendo', quedan: function (n) { return '(' + n + ' mais)'; } }
  }[L] || null;
  if (!T) T = { filtrar: 'Filtrar', ocultarF: 'Ocultar filtros', mas: 'Ver más', todas: 'Ver todo', menos: 'Mostrar menos', seguir: 'Seguir leyendo', quedan: function (n) { return '(' + n + ' más)'; } };
  var RUTA = location.pathname, HOST = location.hostname.replace(/^www\./, '');

  function visibles(el) {
    return Array.prototype.filter.call(el.children, function (c) { return !c.hidden && c.offsetParent !== null && !c.classList.contains('az-oc'); });
  }
  function boton(texto) {
    var b = d.createElement('button'); b.type = 'button'; b.className = 'az-vermas'; b.textContent = texto; return b;
  }

  /* --- listas largas: las primeras n y «Ver más» --- */
  function verMas(lista, n, paso, sel) {   // sel: solo cuentan los hijos que lo cumplen (p. ej. 'article.rt')
    if (!lista || lista.hasAttribute('data-az-orden') || lista.closest('nav,header,footer,form,dialog,[data-az-sin-orden]')) return;
    var items = visibles(lista).filter(function (x) { return !sel || x.matches(sel); });
    if (items.length <= n + 3) return;
    lista.setAttribute('data-az-orden', '1');
    var ocultos = items.slice(n);
    ocultos.forEach(function (x) { x.classList.add('az-oc'); });
    var b = boton(''), obs;
    function rotulo() { b.textContent = (paso ? T.mas : T.todas) + ' ' + T.quedan(ocultos.length); }
    function soltar(externo) {
      if (obs) obs.disconnect();
      if (externo) lista.removeAttribute('data-az-orden');   // la página lo cambió al cargar: la segunda pasada puede volver a ordenarla
      ocultos.forEach(function (x) { x.classList.remove('az-oc'); }); ocultos = [];
      if (b.parentNode) b.parentNode.removeChild(b);
    }
    rotulo();
    b.setAttribute('aria-controls', lista.id || (lista.id = 'azl' + Math.random().toString(36).slice(2, 8)));
    b.addEventListener('click', function () {
      var salen = paso ? ocultos.splice(0, paso) : ocultos.splice(0);
      salen.forEach(function (x) { x.classList.remove('az-oc'); });
      var f = salen[0] && salen[0].querySelector('a,button'); if (f) try { f.focus({ preventScroll: true }); } catch (e) {}
      if (!ocultos.length) soltar(false); else rotulo();
    });
    var tras = sel ? items[items.length - 1] : lista; tras.parentNode.insertBefore(b, tras.nextSibling);
    // la página filtra o repinta la lista: se suelta todo para que nunca falten resultados
    try {
      obs = new MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) if (ms[i].type === 'childList' || ms[i].attributeName !== 'class') { soltar(true); return; }
      });
      obs.observe(lista, { childList: true, attributes: true, subtree: false, attributeFilter: ['style', 'hidden'] });
      items.forEach(function (x) { obs.observe(x, { attributes: true, attributeFilter: ['style', 'hidden'] }); });
    } catch (e) {}
  }

  /* --- textos largos: el comienzo y «Seguir leyendo» --- */
  function plegarTexto(sec, alto) {
    if (!sec || sec.hasAttribute('data-az-orden') || sec.scrollHeight < alto * 1.7) return;
    try { if (location.hash && sec.querySelector('[id="' + decodeURIComponent(location.hash.slice(1)).replace(/"/g, '') + '"]')) return; } catch (e) {}   // se llegó a algo de dentro
    sec.setAttribute('data-az-orden', '1'); sec.classList.add('az-pleg'); sec.style.setProperty('--az-alto', alto + 'px');
    var b = boton(T.seguir); b.setAttribute('aria-expanded', 'false');
    b.addEventListener('click', function () {
      var abierto = sec.classList.toggle('az-pleg-abierto');
      b.textContent = abierto ? T.menos : T.seguir; b.setAttribute('aria-expanded', abierto ? 'true' : 'false');
      if (!abierto) sec.scrollIntoView({ block: 'start' });
    });
    sec.parentNode.insertBefore(b, sec.nextSibling);
  }

  /* --- secciones con título: plegadas, el título abre y cierra --- */
  function plegarSeccion(sec, cab) {
    if (!sec || !cab || sec.hasAttribute('data-az-orden')) return;
    sec.setAttribute('data-az-orden', '1'); sec.classList.add('az-cerrada');
    var b = d.createElement('button'); b.type = 'button'; b.className = 'az-cab-pleg'; b.setAttribute('aria-expanded', 'false');
    while (cab.firstChild) b.appendChild(cab.firstChild);
    cab.appendChild(b);
    b.addEventListener('click', function () {
      var abierta = !sec.classList.toggle('az-cerrada'); b.setAttribute('aria-expanded', abierta ? 'true' : 'false');
    });
  }

  /* --- filtros en el móvil: detrás de un botón «Filtrar» (con cuántos hay puestos) --- */
  function plegarFiltros(box) {
    if (!box || box.hasAttribute('data-az-orden') || w.innerWidth >= 700) return;
    var campos = box.querySelectorAll('select, input:not([type=hidden]):not([type=search])');
    if (campos.length < 3) return;
    box.setAttribute('data-az-orden', '1'); box.classList.add('az-oc');
    var b = boton(T.filtrar); b.classList.add('az-filtrar'); b.setAttribute('aria-expanded', 'false');
    b.setAttribute('aria-controls', box.id || (box.id = 'azf' + Math.random().toString(36).slice(2, 8)));
    function puestos() {
      return Array.prototype.filter.call(campos, function (c) {
        return c.tagName === 'SELECT' ? c.selectedIndex > 0 : (c.type === 'checkbox' || c.type === 'radio') ? c.checked !== c.defaultChecked : c.value && c.value !== c.defaultValue;
      }).length;
    }
    function rotulo() { var n = puestos(), ab = !box.classList.contains('az-oc'); b.textContent = (ab ? T.ocultarF : T.filtrar) + (n ? ' (' + n + ')' : ''); }
    b.addEventListener('click', function () { box.classList.toggle('az-oc'); b.setAttribute('aria-expanded', box.classList.contains('az-oc') ? 'false' : 'true'); rotulo(); });
    box.addEventListener('change', rotulo);
    box.parentNode.insertBefore(b, box);
  }

  function ordenar() {
    var q = function (s, r) { return Array.prototype.slice.call((r || d).querySelectorAll(s)); };
    // guías largas al final de tests, calculadoras y ejercicios; guías de cada universidad
    q('section.az-guia, section.guia-ia').forEach(function (s) { if (s.getAttribute('data-az') !== 'guia-v2') plegarTexto(s, 560); });   // 28/12/2026: las guías de MIND ya ordenadas en tarjetas se ven enteras
    // novedades: hoy y ayer abiertos; el resto, plegado bajo su fecha. Dentro de cada día, las 8 primeras
    if (HOST === 'aurzane.com' && /^\/novedades\/?$/.test(RUTA)) {
      q('.nv-g').forEach(function (g) { verMas(g, 8, 0); });   // antes de plegar: dentro de un día plegado no se ve nada que contar
      q('section.nv-dia').forEach(function (s, i) { if (i >= 2) plegarSeccion(s, s.querySelector('h2')); });
    }
    if (HOST === 'aurzane.com' && /^\/mapa\/?$/.test(RUTA)) q('main ul, ul').forEach(function (u) { verMas(u, 12, 0); });
    if (HOST === 'aurzane.com' && /^\/frases\/?$/.test(RUTA)) q('.lista').forEach(function (l) { verMas(l, 24, 24); });
    if (HOST === 'aurzane.com' && /^\/biblioteca\/recientes\/?$/.test(RUTA)) {
      var r = d.querySelector('article.rt'); if (r) verMas(r.parentElement, 20, 20, 'article.rt');
    }
    // portada de cada mundo: artículos recientes, 3 en el móvil y 6 en el ordenador, y «Ver todas»
    q('#recentSection .editorial-grid').forEach(function (g) { verMas(g, w.innerWidth < 700 ? 3 : 6, 0); });
    q('.filtros').forEach(plegarFiltros);
    // portada de AURZANE en el móvil: los 6 primeros tests y «Ver todos»
    if (HOST === 'aurzane.com' && /^\/(index\.html)?$/.test(RUTA) && w.innerWidth < 700) q('#tests .t-grid').forEach(function (g) { verMas(g, 6, 0); });
    // cualquier otra lista sencilla de muchos enlaces (más de 24) dentro del contenido
    q('main ul, main ol').forEach(function (u) {
      var k = visibles(u);
      if (k.length > 24 && k.every(function (li) { return li.tagName === 'LI' && li.querySelector('a'); }) && u.getBoundingClientRect().height > 900) verMas(u, 12, 0);
    });
  }
  w.AurzaneOrden = { ordenar: ordenar, verMas: verMas, plegarTexto: plegarTexto };
  function iniciar() { ordenar(); setTimeout(ordenar, 2500); setTimeout(ordenar, 6000); }   // segunda pasada: listas que otros scripts pintan después
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(window, document);
