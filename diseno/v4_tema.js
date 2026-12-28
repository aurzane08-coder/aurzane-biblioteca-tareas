/* Tema único para todo AURZANE (rediseño v4, 22/11/2026)
   - Todas las páginas empiezan en CLARO. Solo se ven en oscuro si la persona lo elige con «Tema».
   - La elección se guarda en una cookie de .aurzane.com (az_tema), así vale en aurzane.com y en todos los mundos.
   - No se sigue el tema del sistema operativo: el sitio se ve igual para todos hasta que alguien lo cambia.
   - Las páginas antiguas leen localStorage('aurzane-tema'); se sincroniza ANTES de que lo lean, y cualquier cambio de
     data-tema que haga su botón se copia a la cookie. */
(function (d, w) {
  var html = d.documentElement, CK = 'az_tema';
  function leer() { var m = d.cookie.match(/(?:^|;\s*)az_tema=(claro|oscuro)/); return m ? m[1] : 'claro'; }
  function guardar(t) {
    try { d.cookie = CK + '=' + t + ';path=/;max-age=31536000;SameSite=Lax' + (/aurzane\.com$/.test(location.hostname) ? ';domain=.aurzane.com' : ''); } catch (e) {}
    try { w.localStorage.setItem('aurzane-tema', t); } catch (e) {}
  }
  var t = leer();
  try { w.localStorage.setItem('aurzane-tema', t); } catch (e) {}
  if (t === 'oscuro') html.setAttribute('data-tema', 'oscuro'); else html.removeAttribute('data-tema');
  html.classList.add('az-v4');
  // v4 tiene una sola identidad (verde y champán): las paletas del diseño anterior que alguien eligiera (grafito, púrpura…) ya no se aplican
  // También se quitan los colores que esa paleta antigua escribía en el estilo de la página (--navy-2…): tapaban los de v4 y,
  // en claro, dejaban tarjetas negras con texto oscuro (panel de administración, 23/11/2026).
  var VIEJAS = ['--navy-950', '--navy-900', '--navy-800', '--navy-700', '--navy', '--navy-2', '--navy-3', '--navy-4', '--gold', '--gold-light',
    '--gold-deep', '--gold-rgb', '--accent', '--accent-light', '--accent-dark', '--accent-dim', '--acento-grad'];
  function paleta() { var c = html.className, n = c.replace(/\bpaleta-(?!dorado\b)[a-z]+\b/g, '').replace(/\s+/g, ' ').trim(); if (!/\bpaleta-dorado\b/.test(n)) n += ' paleta-dorado'; if (n !== c) html.className = n;
    for (var i = 0; i < VIEJAS.length; i++) if (html.style.getPropertyValue(VIEJAS[i])) html.style.removeProperty(VIEJAS[i]); }
  paleta(); if (w.MutationObserver) new MutationObserver(paleta).observe(html, { attributes: true, attributeFilter: ['class', 'style'] });
  w.AurzaneTema = { actual: function () { return html.getAttribute('data-tema') === 'oscuro' ? 'oscuro' : 'claro'; },
    poner: function (n) { if (n === 'oscuro') html.setAttribute('data-tema', 'oscuro'); else html.removeAttribute('data-tema'); },
    alternar: function () { this.poner(this.actual() === 'oscuro' ? 'claro' : 'oscuro'); } };
  if (w.MutationObserver) new MutationObserver(function () { var n = w.AurzaneTema.actual(); if (n !== leer()) guardar(n); })
    .observe(html, { attributes: true, attributeFilter: ['data-tema'] });
})(document, window);

/* v4: en las guías de tests y calculadoras se mostraba la imagen de redes (og.jpg, un cartel generado) como si fuera una foto.
   Se sustituye por la foto real de la propia página (Unsplash, la misma de su cabecera); si no hay foto real, el cartel se quita. */
(function (d) {
  function cambiar() {
    var figs = d.querySelectorAll('figure img[src$="/og.jpg"],figure img[src$="/og.png"],figure img[src$="/og.webp"]');
    if (!figs.length) return;
    var ref = d.querySelector('.hero img[src*="images.unsplash.com"],main img[src*="images.unsplash.com"],img[src*="images.unsplash.com"]');
    Array.prototype.forEach.call(figs, function (im) {
      var f = im.closest('figure'); if (!f) return;
      if (!ref) { f.parentNode.removeChild(f); return; }
      im.removeAttribute('srcset'); im.src = ref.src.replace(/([?&])w=\d+/, '$1w=1400'); im.alt = '';
      var c = f.querySelector('figcaption'); if (c) c.parentNode.removeChild(c);
      f.classList.add('az-v4-foto');
    });
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { setTimeout(cambiar, 700); }); else setTimeout(cambiar, 700);
})(document);
/* Cifras aproximadas (22/11/2026, pedido de Adrián): los conteos del catálogo se muestran redondeados hacia abajo,
   1.580 artículos → «1.000+ artículos», 748 libros → «700+ libros». Menos de 100 se deja exacto. Solo toca números seguidos
   de lo que se cuenta (artículos, libros, papers, universidades…); nunca puntuaciones, precios, fechas, notas ni porcentajes.
   Las cifras salen de los datos reales y se rellenan solas: esto solo cambia cómo se muestran, también las que llegan después. */
(function (d) {
  var COSAS = '(?:art[íi]culos|libros|papers|estudios|universidades|instituciones|institutos|centros|carreras|grados|titulaciones|frases|autores|fichas|t[íi]tulos|gu[íi]as|lecciones|preguntas|p[áa]ginas|recursos|referencias|fuentes|articles|books|universities|studies)';
  var EN_TEXTO = new RegExp('(^|[^\\d.,+\\-])(\\d{1,3}(?:\\.\\d{3})+|\\d{3,})(?![\\d.,%+€$])(\\s+(?:[a-záéíóúñ]+\\s+){0,2}' + COSAS + '\\b)', 'gi');
  var SOLO = /^\s*(\d{1,3}(?:\.\d{3})+|\d{3,})\s*$/, LUEGO = new RegExp('^\\s*(?:[a-záéíóúñ]+\\s+){0,2}' + COSAS + '\\b', 'i');
  var NO = 'script,style,textarea,input,select,code,pre,[contenteditable],.no-aprox,.az-no-aprox';
  function aprox(t) {
    var n = parseInt(String(t).replace(/\./g, ''), 10); if (!(n >= 100) || n >= 1e9) return null;
    var p = n < 1000 ? 100 : 1000, r = Math.floor(n / p) * p;
    return String(r).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + '+';
  }
  function siguiente(nodo) {   // texto que viene justo después (etiqueta de la cifra), subiendo dos niveles como mucho
    for (var x = nodo, k = 0; x && k < 3; x = x.parentNode, k++) {
      for (var s = x.nextSibling; s; s = s.nextSibling) { var t = s.textContent; if (t && t.trim()) return t; }
    }
    return '';
  }
  function pasar(raiz) {
    if (!raiz || !d.body) return;
    var w = d.createTreeWalker(raiz, NodeFilter.SHOW_TEXT, null), nodos = [], n;
    while ((n = w.nextNode())) nodos.push(n);
    nodos.forEach(function (t) {
      var p = t.parentElement; if (!p || p.closest(NO)) return;
      var v = t.nodeValue; if (!v || !/\d{3}/.test(v.replace(/\./g, ''))) return;
      var m = v.match(SOLO);
      if (m) { if (LUEGO.test(siguiente(t))) { var a = aprox(m[1]); if (a) t.nodeValue = v.replace(m[1], a); } return; }
      var nv = v.replace(EN_TEXTO, function (todo, pre, num, resto) { var a = aprox(num); return a ? pre + a + resto : todo; });
      if (nv !== v) t.nodeValue = nv;
    });
  }
  var cola = null;
  function luego() { if (cola) return; cola = setTimeout(function () { cola = null; pasar(d.body); }, 250); }
  function iniciar() { pasar(d.body); try { new MutationObserver(luego).observe(d.body, { childList: true, subtree: true, characterData: true }); } catch (e) {} }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document);
/* Cabeceras oscuras sin foto (universidades, OVP, páginas sueltas): llevan la foto real de la página (su og:image, que ya son
   fotos reales) bajo el velo verde, como en la guía visual. Si la página no tiene foto propia, se queda como está. */
(function (d) {
  function fotoCab() {
    if (d.documentElement.classList.contains('az-v4-herofoto')) return;
    var og = d.querySelector('meta[property="og:image"]'), u = og && og.content;
    var cab = d.querySelector('main > .hero, section.hero, header.hero, .u-hero, .hero-wrap, .world-header, main > header:first-child, body > div.h, .tx-hero, main > .tema-hero'); if (!cab) return;
    var cs = getComputedStyle(cab); if (/url\(/.test(cs.backgroundImage)) return;
    var cols = ((cs.backgroundColor + ' ' + cs.backgroundImage).match(/rgba?\([^)]+\)|color\(srgb [^)]+\)/g) || []).map(function (x) {
        var k = /^color/.test(x), v = x.replace(/rgba?\(|color\(srgb |\)/g, '').split(/[ ,\/]+/).filter(Boolean).map(Number);
        return k ? [v[0] * 255, v[1] * 255, v[2] * 255, v.length > 3 ? v[3] : 1] : v; })
      .filter(function (c) { return c.length < 4 || c[3] >= .5; });
    var c = cols[0]; if (!c) return;
    if (.2126 * c[0] + .7152 * c[1] + .0722 * c[2] > 90) return;   // solo cabeceras oscuras: el texto claro sigue legible (también con foto del catálogo)
    if (!u || /og-portada|logo|portadas?\//i.test(u)) {   // sin foto propia: una del catálogo según el título de la página
      if (window.AurzaneBanco && !cab.__v4b) { cab.__v4b = 1; window.AurzaneBanco.listo(function () { var f = window.AurzaneBanco.foto((d.documentElement.className.match(/az-ds-(mind|nexus|live|learn|build|ovp)/) || [0, 'general'])[1], d.title, 1600); if (f) { var m = d.querySelector('meta[property="og:image"]'); cab.style.setProperty('--v4-foto', 'url("' + f + '")'); cab.setAttribute('data-v4-foto', '1'); d.documentElement.classList.add('az-v4-cabfoto'); } }); }
      return;
    }
    cab.style.setProperty('--v4-foto', 'url("' + u.replace(/"/g, '%22') + '")'); cab.setAttribute('data-v4-foto', '1');
    d.documentElement.classList.add('az-v4-cabfoto');
  }
  if (d.readyState === 'complete') setTimeout(fotoCab, 300); else window.addEventListener('load', function () { setTimeout(fotoCab, 300); });
})(document);
/* Catálogo de imágenes (índice aurzane.com/catalogo/imagenes.json, unos cientos de KB; las fotos salen de los CDN de Unsplash y Pexels
   en AVIF, sin ocupar espacio en SiteGround): elige una foto real según el mundo y el tema del texto, distinta para cada texto.
   AurzaneBanco.foto(mundo, texto, ancho) devuelve la URL (o null si el índice aún no cargó); AurzaneBanco.listo(fn) avisa al cargar. */
(function (w, d) {
  if (w.AurzaneBanco) return;
  var idx = null, cola = [], INDICE = 'https://aurzane.com/catalogo/imagenes.json';
  var CLAVES = [
    [/ansiedad|anxi|p[áa]nico|panic|worry|preocupa/i, 'mind', 'ansiedad'], [/depres|tristeza|sadness|mood|[áa]nimo/i, 'mind', 'tristeza'],
    [/estr[ée]s|stress|burnout|agotamiento/i, 'mind', 'estres'], [/cerebr|brain|neuro|cognit/i, 'mind', 'cerebro'],
    [/terapia|therap|counsel|psicoterap/i, 'mind', 'terapia'], [/mindful|medita|atenci[óo]n plena/i, 'mind', 'meditacion'],
    [/sue[ñn]o|sleep|insomn|dormir/i, 'mind', 'sueno'], [/pareja|couple|marital|romantic|amor/i, 'mind', 'pareja'],
    [/famil|parent|padres|madre|padre|crianza/i, 'mind', 'familia'], [/ni[ñn]|child|infan|kid|beb[ée]/i, 'mind', 'infancia'],
    [/adolesc|teen|youth|j[óo]ven/i, 'mind', 'adolescentes'], [/older|elder|aging|envejec|mayores|dementia|demencia|alzheimer/i, 'mind', 'mayores'],
    [/emoci|emotion|feeling|sentimiento/i, 'mind', 'emociones'], [/autoestima|self-esteem|self-efficacy|autoeficacia|confianza/i, 'mind', 'autoestima'],
    [/soledad|loneli|isolat|aislamiento/i, 'mind', 'soledad'],
    [/universi|higher education|college|campus|facultad/i, 'nexus', 'campus'], [/estudiante|student|alumn/i, 'nexus', 'estudiantes'],
    [/graduat|career|carrera|employab|vocaci/i, 'nexus', 'graduacion'], [/teach|docen|profesor|lecture|ense[ñn]/i, 'nexus', 'clase'],
    [/laborator|experiment/i, 'nexus', 'laboratorio'], [/artificial|machine learning|software|algorit|digital|comput|tecnolog|internet/i, 'nexus', 'tecnologia'],
    [/research|investigaci|scien|cienc/i, 'nexus', 'investigacion'],
    [/diet|nutri|food|aliment|obes|comida/i, 'live', 'alimentacion'], [/exercis|ejercicio|physical activity|actividad f[íi]sica|running|correr|fitness/i, 'live', 'correr'],
    [/yoga/i, 'live', 'yoga'], [/water|hidrat|agua/i, 'live', 'agua'], [/pregnan|embaraz|maternal|birth|parto/i, 'live', 'embarazo'],
    [/clinic|patient|paciente|hospital|medical|m[ée]dic|salud|health/i, 'live', 'medico'], [/sport|deport|athlet|atleta/i, 'live', 'deporte'],
    [/lectura|reading|literacy|libro|book/i, 'learn', 'lectura'], [/aprend|learning|study|estudi/i, 'learn', 'estudiar'],
    [/aula|classroom|school|escuela|colegio/i, 'learn', 'aula'], [/online|e-learning|mooc|virtual/i, 'learn', 'online'],
    [/idioma|language|bilingu|lengua/i, 'learn', 'idiomas'], [/memoria|memory/i, 'learn', 'memoria'], [/escritura|writing|escribir/i, 'learn', 'escritura'],
    [/atenci[óo]n|attention|focus|concentr|tdah|adhd/i, 'learn', 'concentracion'],
    [/hipoteca|mortgage/i, 'build', 'llaves'], [/alquiler|rent/i, 'build', 'pisos'], [/vivienda|housing|home|house|hogar/i, 'build', 'vivienda'],
    [/ahorro|saving|pensi[óo]n|retire|jubil/i, 'build', 'jubilacion'], [/financ|money|dinero|income|ingreso|econom|sueldo|salario/i, 'build', 'dinero'],
    [/architect|arquitect|urban|ciudad|city/i, 'build', 'arquitectura'], [/construct|obra|reforma/i, 'build', 'obra'],
    [/energ|solar|climat|emisi|emission/i, 'build', 'energia'], [/trabaj|work|employ|labor|empleo/i, 'build', 'trabajo']
  ];
  var VISTAS = {}, VETO = /\b(rally|protest|demonstrat|placard|signs?\b|banner|poster|graffiti|weapon|guns?\b|sword|knife|blood|cigar|smok|alcohol|beer|wine|drunk|politic|flag|police|military|text|words?\b|quote|newspaper|skull)/i;
  function h(s) { var x = 2166136261; s = String(s || ''); for (var i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return x >>> 0; }
  function foto(mundo, texto, ancho) {
    if (!idx) return null;
    var t = String(texto || ''), m = null, tema = null;
    for (var i = 0; i < CLAVES.length; i++) if (CLAVES[i][0].test(t)) { m = CLAVES[i][1]; tema = CLAVES[i][2]; break; }
    var lista = m && idx[m] && idx[m][tema];
    if (!lista || !lista.length) {   // sin tema reconocible: cualquier foto del mundo (o general), siempre la misma para el mismo texto
      var mm = idx[mundo] || idx.general || {}; lista = [];
      Object.keys(mm).forEach(function (k) { if (k !== 'textura') lista = lista.concat(mm[k]); });   // las texturas lisas no sirven de foto principal
    }
    if (!lista.length) return null;
    var i0 = h(t + mundo) % lista.length, k = 0, x = lista[i0], w = (ancho || 640) > 800 ? 1600 : 640;
    while (k < lista.length && (VISTAS[x.r || x.p] || VETO.test(x.t || '')) && (VISTAS[x.r || x.p] !== t)) { k++; x = lista[(i0 + k) % lista.length]; }   // no repetir foto en la misma página
    VISTAS[x.r || x.p] = t;
    if (x.r) return x.r + '?w=' + w + '&h=' + Math.round(w * .625) + '&fit=crop&q=70&auto=format';
    return 'https://images.pexels.com/photos/' + x.p + '/pexels-photo-' + x.p + '.jpeg?auto=compress&cs=tinysrgb&w=' + w + '&h=' + Math.round(w * .625) + '&fit=crop';
  }
  w.AurzaneBanco = { foto: foto, listo: function (f) { if (idx) f(); else cola.push(f); } };
  try {
    fetch(INDICE).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { if (!j) return; idx = j; cola.splice(0).forEach(function (f) { try { f(); } catch (e) {} }); }).catch(function () {});
  } catch (e) {}
})(window, document);
/* Research Hub: cada paper lleva una foto del banco acorde a su tema (antes la misma miniatura para todo un mundo) */
(function (d) {
  function fotos() {
    var l = d.getElementById('list'); if (!l || !window.AurzaneBanco) return;
    var M = { mind: 1, nexus: 1, live: 1, learn: 1, build: 1 };
    [].forEach.call(l.querySelectorAll('.paper:not([data-v4f])'), function (p) {
      var mu = ((p.getAttribute('style') || '').match(/--(mind|nexus|live|learn|build)\)/) || [])[1] || 'general';
      var t = ((p.querySelector('h3') || {}).textContent || '') + ' ' + ((p.querySelector('.abstract') || {}).textContent || '').slice(0, 300);
      var u = window.AurzaneBanco.foto(M[mu] ? mu : 'general', t, 640); if (!u) return;
      p.style.setProperty('--img', 'url("' + u + '")'); p.setAttribute('data-v4f', '1');
    });
  }
  function iniciar() {
    var l = d.getElementById('list'); if (!l) return;
    window.AurzaneBanco && window.AurzaneBanco.listo(fotos);
    try { new MutationObserver(function () { fotos(); }).observe(l, { childList: true }); } catch (e) {}
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document);
/* Research Hub con ?mundo=: es la biblioteca de ese mundo (las bibliotecas de cada mundo redirigen aquí). Título y foto del mundo. */
(function (d) {
  if (!/\/research\.html$/.test(location.pathname)) return;
  var m = (new URLSearchParams(location.search).get('mundo') || '').toLowerCase();
  var N = { mind: 'MIND', nexus: 'NEXUS', live: 'LIVE', learn: 'LEARN', build: 'BUILD' };
  var F = { mind: '1559757175-5700dde675bc', nexus: '1541339907198-e08756dedf3f', live: '1454496522488-7a8e488e8606', learn: '1481627834876-b7833e8f5570', build: '1461360370896-922624d12aa1' };
  if (!N[m]) return;
  function poner() {
    var h = d.querySelector('.hero-wrap'); if (h) h.style.setProperty('--v4-rh-foto', 'url("https://images.unsplash.com/photo-' + F[m] + '?q=70&w=2000&auto=format&fit=crop")');
    var t = d.querySelector('.hero-wrap h1'); if (t && !t.hasAttribute('data-v4')) { t.setAttribute('data-v4', '1'); t.innerHTML = 'Biblioteca científica de <span>' + N[m] + '</span>'; }
    var pp = d.querySelector('.hero-wrap .hero p'); if (pp && !pp.hasAttribute('data-v4')) { pp.setAttribute('data-v4', '1'); pp.textContent = 'Los papers de acceso abierto de ' + N[m] + ': título, resumen oficial y enlace directo a la fuente. Puedes buscar también en los otros cuatro mundos.'; }
    if (!/Biblioteca de /.test(d.title)) d.title = 'Biblioteca científica de ' + N[m] + ' | AURZANE';
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', poner); else poner();
})(document);
/* Tarjetas de ejercicios y herramientas sin foto (a.scard): foto real del banco según el ejercicio, arriba de la tarjeta */
(function (d) {
  function poner() {
    if (!window.AurzaneBanco) return;
    [].forEach.call(d.querySelectorAll('a.scard:not(.az-cf):not([data-v4f])'), function (a) {
      var cm = (d.documentElement.className.match(/az-ds-(mind|nexus|live|learn|build|ovp)/) || [])[1] || 'general';   // el mundo de la página decide el banco
      var t = (a.textContent || '') + ' ' + (a.getAttribute('data-obj') || '') + (cm === 'mind' ? ' meditación calma' : '');
      // 28/12/2026 (Adrian): los ejercicios de relajación no llevan fotos de gente angustiada (salían por «ansiedad»): paisajes y calma
      if (/\/ejercicios\//.test(a.getAttribute('href') || '')) t = 'meditación calma';
      var u = window.AurzaneBanco.foto(cm, t, 640); if (!u) return;
      var im = d.createElement('img'); im.className = 'v4-foto'; im.src = u; im.alt = ''; im.loading = 'lazy'; im.width = 640; im.height = 400;
      a.insertBefore(im, a.firstChild); a.setAttribute('data-v4f', '1');
    });
  }
  function iniciar() { if (d.querySelector('a.scard') && window.AurzaneBanco) window.AurzaneBanco.listo(poner); }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document);
/* OVP: cada instrumento con una foto real del banco (orientación, estudiantes, estudio) */
(function (d) {
  if (!/(^|\.)ovp\.aurzane\.com$/.test(location.hostname)) return;
  var T = ['orientación vocacional carrera', 'estudiantes universidad', 'autoestima confianza', 'estudiar hábitos aula', 'concentración atención memoria', 'graduación carrera universidad'];
  function poner() {
    [].forEach.call(d.querySelectorAll('.instrumento:not([data-v4f])'), function (el, i) {
      var u = window.AurzaneBanco && window.AurzaneBanco.foto('nexus', T[i % T.length] + ' ' + el.textContent.slice(0, 80), 640); if (!u) return;
      var im = d.createElement('img'); im.className = 'v4-foto'; im.src = u; im.alt = ''; im.loading = 'lazy'; im.width = 640; im.height = 360;
      el.insertBefore(im, el.firstChild); el.setAttribute('data-v4f', '1');
    });
  }
  function iniciar() { if (window.AurzaneBanco) window.AurzaneBanco.listo(poner); }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document);
/* Calculadoras: el panel del formulario se estira hasta el del resultado y rellena el hueco con la foto de la portada */
(function (d) {
  function poner(n) {
    var app = d.querySelector('.app'), hv = d.querySelector('[data-v4-foto]');
    var f = hv && (hv.style.getPropertyValue('--v4-foto') || getComputedStyle(hv).getPropertyValue('--v4-foto'));
    var fo = app && app.querySelector(':scope > .panel:not(.res)'), re = app && app.querySelector(':scope > .res');
    if (app && f && f.trim() && fo && re) {   // solo si al formulario le sobra hueco frente al resultado
      if (re.offsetHeight - fo.offsetHeight > 140) { app.style.setProperty('--v4-app-foto', f.trim()); app.classList.add('v4-app-foto'); return; } }
    if (n < 20) setTimeout(function () { poner(n + 1); }, 300);
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { poner(0); }); else poner(0);
})(document);
/* Páginas informativas y legales: cada una con su propia foto en la columna lateral (del catálogo, según el título) */
(function (d) {
  function poner() {
    var m = d.querySelector('body > div.h ~ main.w'); if (!m || d.querySelector('.ficha, .rt') || !window.AurzaneBanco) return;
    window.AurzaneBanco.listo(function () {
      var t = (d.querySelector('body > div.h h1') || {}).textContent || d.title;
      var f = window.AurzaneBanco.foto('general', t + ' ' + location.pathname, 900); if (f) m.style.setProperty('--v4-info-foto', 'url("' + f + '")');
    });
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', poner); else poner();
})(document);
/* Tarjetas con la misma foto repetida en una página (artículos que comparten imagen, etc.): la repetida se cambia por otra del catálogo según su texto */
(function (d) {
  function base(u) { return String(u || '').split('?')[0]; }
  function quitar() {
    if (!window.AurzaneBanco) return;
    window.AurzaneBanco.listo(function () {
      var vistas = {}, cm = (d.documentElement.className.match(/az-ds-(mind|nexus|live|learn|build|ovp)/) || [0, 'general'])[1];
      [].forEach.call(d.querySelectorAll('main img, .wrap img, section img'), function (im) {
        var b = base(im.currentSrc || im.src); if (!b || /logo|portada|cover|avatar|icon/i.test(b + ' ' + im.className)) return;
        var card = im.closest('a, article, li'); if (!card || im.closest('.libro, .portada, .rp, .book')) return;
        var r = im.getBoundingClientRect(); if (r.width && r.width < 120) return;
        if (!vistas[b]) { vistas[b] = 1; return; }
        var m = (card.getAttribute('href') || '').match(/(mind|nexus|live|learn|build)\.aurzane|mundo=(mind|nexus|live|learn|build)/);
        var u = window.AurzaneBanco.foto(m ? (m[1] || m[2]) : cm, (card.textContent || '').slice(0, 220), 640);
        if (u && !vistas[base(u)]) { vistas[base(u)] = 1; im.removeAttribute('srcset'); im.src = u; }
      });
    });
  }
  function ir() { quitar(); setTimeout(quitar, 2500); }   // también tras cargar las tarjetas que llegan por JS
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', ir); else ir();
})(document);
/* Páginas en inglés (html lang="en"): la cabecera común en inglés y sin el menú del mundo en español (la página trae el suyo) */
(function (d) {
  // 21/12/2026: también portugués (fichas de NEXUS de Brasil en /pt/)
  var PT = /^pt\b/i.test(d.documentElement.lang || '');
  if (!/^en\b/i.test(d.documentElement.lang || '') && !PT) return;
  var T = { 'Buscar en AURZANE': 'Search AURZANE', 'Guardados': 'Saved', 'Tema': 'Theme', 'Mi AURZANE': 'My AURZANE', 'Entrar': 'Sign in', 'Saltar al contenido': 'Skip to content',
            'Cerrar': 'Close', 'Buscar': 'Search', 'Menú': 'Menu', 'Guardar': 'Save', 'Guardado': 'Saved', 'Guardar esta página': 'Save this page',
            'Quitar de guardados': 'Remove from saved', 'Opciones: idioma, colores y reportar un problema': 'Options: language, colours and report a problem' };
  // pie común (23/11/2026): también en inglés
  var P = { 'Psicología, aprendizaje y bienestar con base científica. Tests, cursos y herramientas gratis, creados y revisados por un psicólogo clínico.':
              'Science-based psychology, learning and wellbeing. Free tests, courses and tools, created and reviewed by a clinical psychologist.',
            'Mundos': 'Worlds', 'Mente y tests': 'Mind and tests', 'Universidades y carreras': 'Universities and degrees', 'Salud y día a día': 'Health and everyday life',
            'Cursos': 'Courses', 'Dinero, ingresos y vivienda': 'Money, income and housing', 'Orientación vocacional': 'Career guidance', 'Conocimiento': 'Knowledge',
            'Biblioteca de libros': 'Book library', 'Libros recomendados': 'Recommended books', 'Guías AURZANE': 'AURZANE guides', 'Artículos': 'Articles (Spanish)', 'Frases': 'Quotes (Spanish)',
            'Mi AURZANE': 'My AURZANE', 'Sobre AURZANE': 'About AURZANE', 'Política editorial': 'Editorial policy', 'Contacto': 'Contact', 'Mapa del sitio': 'Site map',
            'Apoya AURZANE': 'Support AURZANE', 'Privacidad': 'Privacy', 'Condiciones de uso': 'Terms of use', 'Aviso legal': 'Legal notice',
            '¿Algo no funciona en esta página?': 'Something not working on this page?', 'Avísanos': 'Let us know', '¿Algo no funciona en esta página? Avísanos': 'Something not working on this page? Let us know' };
  var PS = [['Contenido orientativo: no sustituye la valoración de un profesional.', 'Guidance only: it does not replace an assessment by a professional.']];
  if (PT) {
    T = { 'Buscar en AURZANE': 'Buscar no AURZANE', 'Guardados': 'Salvos', 'Tema': 'Tema', 'Mi AURZANE': 'Meu AURZANE', 'Entrar': 'Entrar', 'Saltar al contenido': 'Pular para o conteúdo',
          'Cerrar': 'Fechar', 'Buscar': 'Buscar', 'Menú': 'Menu', 'Guardar': 'Salvar', 'Guardado': 'Salvo', 'Guardar esta página': 'Salvar esta página',
          'Quitar de guardados': 'Remover dos salvos', 'Opciones: idioma, colores y reportar un problema': 'Opções: idioma, cores e relatar um problema' };
    P = { 'Psicología, aprendizaje y bienestar con base científica. Tests, cursos y herramientas gratis, creados y revisados por un psicólogo clínico.':
            'Psicologia, aprendizagem e bem-estar com base científica. Testes, cursos e ferramentas gratuitos, criados e revisados por um psicólogo clínico.',
          'Mundos': 'Mundos', 'Mente y tests': 'Mente e testes', 'Universidades y carreras': 'Universidades e cursos', 'Salud y día a día': 'Saúde e dia a dia',
          'Cursos': 'Cursos', 'Dinero, ingresos y vivienda': 'Dinheiro, renda e moradia', 'Orientación vocacional': 'Orientação vocacional', 'Conocimiento': 'Conhecimento',
          'Biblioteca de libros': 'Biblioteca de livros', 'Libros recomendados': 'Livros recomendados', 'Guías AURZANE': 'Guias AURZANE', 'Artículos': 'Artigos (em espanhol)', 'Frases': 'Frases (em espanhol)',
          'Sobre AURZANE': 'Sobre o AURZANE', 'Política editorial': 'Política editorial', 'Contacto': 'Contato', 'Mapa del sitio': 'Mapa do site',
          'Apoya AURZANE': 'Apoie o AURZANE', 'Privacidad': 'Privacidade', 'Condiciones de uso': 'Termos de uso', 'Aviso legal': 'Aviso legal',
          '¿Algo no funciona en esta página?': 'Algo não funciona nesta página?', 'Avísanos': 'Avise-nos', '¿Algo no funciona en esta página? Avísanos': 'Algo não funciona nesta página? Avise-nos' };
    PS = [['Contenido orientativo: no sustituye la valoración de un profesional.', 'Conteúdo orientativo: não substitui a avaliação de um profissional.']];
  }
  function pasar() {
    var sub = d.querySelector('nav.az-subnav');
    var nav = d.querySelector('header.az-cab .az-cab-in > nav:not(.az-mundos)');
    if (sub && nav && !nav.getAttribute('data-en')) {   // los enlaces en inglés de la página ocupan el menú del mundo: una sola fila
      var ul = d.createElement('ul');
      [].forEach.call(sub.querySelectorAll('a'), function (a) { var li = d.createElement('li'), b = a.cloneNode(true); b.className = ''; if (location.pathname.indexOf(a.getAttribute('href')) === 0 && a.getAttribute('href') !== '/en/' && a.getAttribute('href') !== '/pt/') b.setAttribute('aria-current', 'page'); li.appendChild(b); ul.appendChild(li); });
      nav.innerHTML = ''; nav.appendChild(ul); nav.setAttribute('data-en', '1'); nav.setAttribute('aria-label', PT ? 'Universidades do Brasil' : /nexus\./.test(location.hostname) ? 'Study in Spain' : 'AURZANE in English'); sub.style.display = 'none';
    }
    if (!PT) [].forEach.call(d.querySelectorAll('.az-pie a[href]'), function (a) {   // 21/12/2026: en inglés, el pie lleva a las páginas legales en inglés
      var m = { 'privacidad.html': 'privacy.html', 'cookies.html': 'cookies.html', 'aviso-legal.html': 'legal-notice.html', 'condiciones.html': 'terms.html',
                'contacto.html': 'contact.html', 'sobre-aurzane.html': 'about.html', 'politica-editorial.html': 'editorial-policy.html' };
      var x = (a.getAttribute('href') || '').match(/^https:\/\/aurzane\.com\/([a-z-]+\.html)$/);
      if (x && m[x[1]]) a.setAttribute('href', 'https://aurzane.com/en/' + m[x[1]]);
    });
    [].forEach.call(d.querySelectorAll('.az-pie *'), function (el) {
      [].forEach.call(el.childNodes, function (n) { if (n.nodeType !== 3) return; var k = n.nodeValue.trim(); if (P[k]) n.nodeValue = n.nodeValue.replace(k, P[k]);
        else PS.forEach(function (x) { if (n.nodeValue.indexOf(x[0]) >= 0) n.nodeValue = n.nodeValue.replace(x[0], x[1]); }); });
    });
    [].forEach.call(d.querySelectorAll('header.az-cab *, a.az-saltar'), function (el) {
      [].forEach.call(el.childNodes, function (n) { if (n.nodeType === 3) { var k = n.nodeValue.trim(); if (T[k]) n.nodeValue = n.nodeValue.replace(k, T[k]); } });
      ['aria-label', 'title', 'placeholder'].forEach(function (a) { var v = el.getAttribute && el.getAttribute(a); if (v && T[v.trim()]) el.setAttribute(a, T[v.trim()]); });
    });
  }
  var obs = null, cola = 0;
  function ir() {
    pasar(); setTimeout(pasar, 800); setTimeout(pasar, 2500);
    var cab = d.querySelector('header.az-cab');   // botones que cambian de texto después (Guardar ↔ Guardado) se vuelven a traducir
    if (cab && !obs && window.MutationObserver) { obs = new MutationObserver(function () { clearTimeout(cola); cola = setTimeout(pasar, 60); }); obs.observe(cab, { subtree: true, childList: true, characterData: true }); }
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', ir); else ir();
})(document);
/* Idioma con versión real (23/11/2026): si la página tiene su versión en inglés (hreflang), elegir English en el selector 🌐 o en el
   aviso automático lleva a esa página escrita en inglés en lugar de traducirla con Google. Quien ya eligió inglés va directo a ella.
   En las páginas en inglés, volver a «Español» deja guardado el español para no rebotar. */
(function (w, d) {
  function cookie(n) { var m = d.cookie.match(new RegExp('(?:^|; )' + n + '=([^;]*)')); return m ? decodeURIComponent(m[1]) : null; }
  function poner(n, v) { var b = n + '=' + v + '; path=/; max-age=' + (365 * 86400) + '; samesite=lax'; d.cookie = b; if (/aurzane\.com$/.test(location.hostname)) d.cookie = b + '; domain=.aurzane.com'; }
  function quitarGT() { var x = 'googtrans=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT'; d.cookie = x; d.cookie = x + '; domain=.aurzane.com'; d.cookie = x + '; domain=' + location.hostname; }
  var en = /^en\b/i.test(d.documentElement.lang || '');
  function alt(l) { var x = d.querySelector('link[rel="alternate"][hreflang="' + l + '"]'); return x && x.href !== location.href ? x.href : ''; }
  if (en) {
    d.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[hreflang="es"]');
      if (a) { poner('aurzane-idioma', 'es'); quitarGT(); }
    }, true);
    return;
  }
  function irEn() { var u = alt('en'); if (!u) return false; poner('aurzane-idioma', 'en'); quitarGT(); location.href = u; return true; }
  // los enlaces hreflang van después de este script en la cabecera: se mira cuando ya está leída
  function revisar() { if (cookie('aurzane-idioma') === 'en' && alt('en')) { quitarGT(); location.replace(alt('en')); } }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', revisar); else revisar();
  d.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.azi-pop [data-l="en"], .azi-aviso .si');
    if (!b) return;
    if (b.matches('.azi-aviso .si') && !/into English\?/.test(b.parentNode.textContent)) return;   // el aviso propone inglés
    if (irEn()) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);
})(window, document);


/* Panel de administración (23/11/2026): no tiene la cabecera común, así que no había dónde cambiar entre claro y oscuro.
   Se añade un botón «Tema» en su barra superior (.az-top), junto a «Ver la web». Usa el mismo tema que el resto de la web. */
(function (d, w) {
  function poner() {
    var barra = d.querySelector('.az-top');
    if (!barra || d.getElementById('azTopTema') || !w.AurzaneTema) return;
    var b = d.createElement('button'); b.type = 'button'; b.id = 'azTopTema';
    function rotulo() { var osc = w.AurzaneTema.actual() === 'oscuro'; b.textContent = osc ? '☀ Modo claro' : '☾ Modo oscuro'; b.title = osc ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'; }
    b.addEventListener('click', function () { w.AurzaneTema.alternar(); rotulo(); });
    rotulo();
    var ver = barra.querySelector('a[href="https://aurzane.com/"]');
    if (ver) barra.insertBefore(b, ver); else barra.appendChild(b);
  }
  function ir() {
    poner();
    if (w.MutationObserver && !d.getElementById('azTopTema')) {
      var o = new MutationObserver(function () { poner(); if (d.getElementById('azTopTema')) o.disconnect(); });
      o.observe(d.body || d.documentElement, { childList: true, subtree: true });
      setTimeout(function () { o.disconnect(); }, 20000);
    }
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', ir); else ir();
})(document, window);

/* Portal de OVP (24/11/2026): portada ancha con foto, foto en cada evaluación y franja de foto en la cabecera de cada sección.
   Fotos reales del banco de AURZANE; la portada usa la misma foto de estudiantes que la portada pública de OVP. */
(function (d, w) {
  if (!/(^|\.)ovp\.aurzane\.com$/.test(location.hostname)) return;
  var PORTADA = 'https://images.unsplash.com/photo-1523240795612-9a054b0db644?w=2000&q=70&auto=format&fit=crop';
  var TEMA = { chaside: 'orientación vocacional carrera', holland: 'estudiantes universidad', af5: 'adolescentes jóvenes',
               'hábitos': 'estudiar hábitos aula', apt: 'concentración atención memoria' };
  var SECC = { 'page-tests': 'estudiante universidad estudiando', 'page-informe': 'lectura libro estudiar', 'page-estudiar': 'universidad campus facultad', 'page-cuenta': 'estudiante aula colegio' };
  function tema(txt) { txt = (txt || '').toLowerCase(); for (var k in TEMA) if (txt.indexOf(k) >= 0) return TEMA[k]; return 'orientación vocacional estudiantes'; }
  function foto(t, ancho) { return w.AurzaneBanco ? w.AurzaneBanco.foto('nexus', t, ancho || 640) : null; }
  function img(el, u, ancho, alto) {
    var im = d.createElement('img'); im.className = 'v4-foto'; im.src = u; im.alt = ''; im.loading = 'lazy'; im.width = ancho; im.height = alto;
    el.insertBefore(im, el.firstChild); el.setAttribute('data-v4f', '1');
  }
  function poner() {
    var hero = d.querySelector('#page-resumen .ov-hero');
    if (hero && !hero.classList.contains('v4-portada')) { hero.style.setProperty('--v4-portada', 'url("' + PORTADA + '")'); hero.classList.add('v4-portada'); }
    [].forEach.call(d.querySelectorAll('.test-card:not([data-v4f])'), function (c) {
      var u = foto(tema((c.querySelector('h3') || c).textContent) + ' ' + (c.querySelector('h3') || c).textContent); if (u) img(c, u, 640, 320);
    });
    [].forEach.call(d.querySelectorAll('#evalsProgressList .ov-tile:not(.ov-add):not([data-v4f])'), function (c) {
      var n = (c.querySelector('.ov-tile-n') || c).textContent; var u = foto(tema(n) + ' ' + n); if (u) img(c, u, 640, 360);
    });
    Object.keys(SECC).forEach(function (id) {
      var h = d.querySelector('#' + id + '>.page-head');
      if (h && !h.classList.contains('v4-franja')) { var u = foto(SECC[id], 1600); if (u) { h.style.setProperty('--v4-portada', 'url("' + u + '")'); h.classList.add('v4-franja'); } }
    });
  }
  function iniciar() {
    if (!d.getElementById('page-resumen')) return;   // solo el portal del cliente
    var ir = function () { poner(); if (w.MutationObserver) new MutationObserver(poner).observe(d.getElementById('shell') || d.body, { childList: true, subtree: true }); };
    if (w.AurzaneBanco) w.AurzaneBanco.listo(ir); else ir();
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document, window);

/* Fotos a petición (24/11/2026): cualquier bloque con data-foto="tema" recibe arriba una foto real del banco según ese tema.
   Así las páginas generadas (NEXUS, OVP…) solo dicen qué tema quieren y el banco elige la foto, sin repetirla en la página. */
(function (d, w) {
  function poner() {
    [].forEach.call(d.querySelectorAll('[data-foto]:not([data-v4f])'), function (el) {
      var m = (d.documentElement.className.match(/az-ds-(mind|nexus|live|learn|build|ovp)/) || [])[1] || 'nexus';
      var u = w.AurzaneBanco.foto(m === 'ovp' ? 'nexus' : m, el.getAttribute('data-foto'), el.offsetWidth > 700 ? 1600 : 640); if (!u) return;
      var im = d.createElement('img'); im.className = 'v4-foto'; im.src = u; im.alt = ''; im.loading = 'lazy'; im.width = 1600; im.height = 400;
      el.insertBefore(im, el.firstChild); el.setAttribute('data-v4f', '1');
    });
  }
  function iniciar() { if (d.querySelector('[data-foto]') && w.AurzaneBanco) w.AurzaneBanco.listo(poner); }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document, window);

/* OVP (24/11/2026): fotos reales también en las tarjetas y bloques de la portada pública y de la guía:
   pasos de «Cómo funciona», la tarjeta del proceso completo, las tres rutas y el cierre final. */
(function (d, w) {
  if (!/(^|\.)ovp\.aurzane\.com$/.test(location.hostname)) return;
  var PASOS = ['estudiante online', 'estudiar aula', 'concentración atención memoria', 'graduación carrera universidad'];
  var RUTAS = ['estudiantes universidad', 'adolescentes jóvenes', 'laboratorio investigacion'];
  function foto(t, ancho) { return w.AurzaneBanco.foto('nexus', t, ancho || 640); }
  function img(el, t, ancho) {
    if (el.hasAttribute('data-v4f')) return;
    var u = foto(t + ' ' + (el.textContent || '').slice(0, 60), ancho); if (!u) return;
    var im = d.createElement('img'); im.className = 'v4-foto'; im.src = u; im.alt = ''; im.loading = 'lazy'; im.width = 640; im.height = 400;
    el.insertBefore(im, el.firstChild); el.setAttribute('data-v4f', '1');
  }
  function poner() {
    [].forEach.call(d.querySelectorAll('.paso'), function (el, i) { img(el, PASOS[i % PASOS.length]); });
    [].forEach.call(d.querySelectorAll('.ovp-plan'), function (el) { img(el, 'orientación vocacional estudiantes', 1600); });
    [].forEach.call(d.querySelectorAll('.og-r'), function (el, i) { img(el, RUTAS[i % RUTAS.length]); });
    var cta = d.querySelector('.cta-final .cta-card') || d.querySelector('.cta-final');
    if (cta && !cta.classList.contains('v4-cta')) { var u = foto('graduación carrera universidad final', 1600); if (u) { cta.style.setProperty('--v4-portada', 'url("' + u + '")'); cta.classList.add('v4-cta'); } }
  }
  function iniciar() {
    if (!w.AurzaneBanco || !d.querySelector('.paso, .ovp-plan, .og-r, .cta-final')) return;
    w.AurzaneBanco.listo(function () { poner(); if (w.MutationObserver) { var o = new MutationObserver(poner); o.observe(d.body, { childList: true, subtree: true }); setTimeout(function () { o.disconnect(); }, 30000); } });
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document, window);

/* MIND (24/11/2026): «Enviármelo por correo» al terminar un test. Solo se manda qué test es, la puntuación y el correo;
   el texto del correo lo pone el servidor (aurzane.com/boletin/resultado.php) a partir de la página oficial del test.
   La casilla del boletín va desmarcada y, si se marca, pide confirmación desde el propio correo. */
(function (d, w) {
  if (!/(^|\.)mind\.aurzane\.com$/.test(location.hostname)) return;
  var m = location.pathname.match(/^\/(test-de-[a-z-]+)\/?$/); if (!m) return;
  var slug = m[1];
  function iniciar() {
    var acc = d.getElementById('accRes');
    if (!acc || !w.CFG || !w.CFG.niveles || d.getElementById('azCorreoBtn')) return;
    var st = d.createElement('style');
    st.textContent = '.az-correo{margin:14px 0 0;padding:18px 20px;border:1px solid var(--border,rgba(0,0,0,.12));border-radius:16px;background:var(--surface,rgba(0,0,0,.03))}' +
      '.az-correo h3{margin:0 0 4px;font-size:1.05rem}.az-correo p{margin:0 0 12px;font-size:.92rem;opacity:.85}' +
      '.az-correo form{display:flex;flex-wrap:wrap;gap:10px;align-items:center}' +
      '.az-correo input[type=email]{flex:1 1 240px;min-width:0;padding:12px 16px;border-radius:99px;border:1px solid var(--border,rgba(0,0,0,.2));font:inherit;background:var(--bg,#fff);color:var(--text,inherit)}' +
      '.az-correo label.az-c-bol{flex:1 1 100%;display:flex;gap:8px;align-items:flex-start;font-size:.88rem;cursor:pointer}' +
      '.az-correo label.az-c-bol input{margin-top:3px}.az-correo .az-c-msg{flex:1 1 100%;margin:4px 0 0;font-size:.92rem;font-weight:600}' +
      '.az-correo .az-c-msg.ok{color:#2f7a52}.az-correo .az-c-msg.no{color:#b3412e}.az-correo small{display:block;margin-top:10px;font-size:.8rem;opacity:.7}' +
      '@media print{.az-correo,#azCorreoBtn{display:none!important}}';
    d.head.appendChild(st);
    var b = d.createElement('button'); b.type = 'button'; b.id = 'azCorreoBtn'; b.className = 'btn btn-linea'; b.textContent = '✉️ Enviármelo por correo';
    acc.appendChild(b);
    var caja = d.createElement('div'); caja.className = 'az-correo'; caja.hidden = true;
    caja.innerHTML = '<h3>Recibe tu resultado por correo</h3><p>Te llega tu puntuación, qué significa y los consejos, para verlo con calma o enseñárselo a un profesional.</p>' +
      '<form novalidate><input type="email" name="email" required autocomplete="email" placeholder="tu@correo.com" aria-label="Tu correo">' +
      '<input type="text" name="web" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true">' +
      '<button class="btn btn-osc" type="submit">Enviar</button>' +
      '<label class="az-c-bol"><input type="checkbox" name="boletin" value="1"> Quiero recibir también el boletín semanal de AURZANE (puedo darme de baja cuando quiera)</label>' +
      '<div class="az-c-msg" role="status" aria-live="polite"></div></form>' +
      '<small>No guardamos tus respuestas ni tu resultado: solo te lo enviamos. Tu correo no se usa para nada más salvo que marques el boletín.</small>';
    acc.parentNode.insertBefore(caja, acc.nextSibling);
    b.addEventListener('click', function () { caja.hidden = !caja.hidden; if (!caja.hidden) caja.querySelector('input[type=email]').focus(); });
    var f = caja.querySelector('form'), msg = caja.querySelector('.az-c-msg'), env = f.querySelector('button');
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var em = f.email.value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)) { msg.className = 'az-c-msg no'; msg.textContent = 'Escribe un correo válido.'; return; }
      if (!w.__res) { msg.className = 'az-c-msg no'; msg.textContent = 'Primero calcula tu resultado.'; return; }
      var datos = new URLSearchParams({ test: slug, puntos: String(w.__res.valor), email: em, web: f.web.value });
      if (f.boletin.checked) datos.append('boletin', '1');
      env.disabled = true; msg.className = 'az-c-msg'; msg.textContent = 'Enviando…';
      fetch('https://aurzane.com/boletin/resultado.php', { method: 'POST', body: datos }).then(function (r) { return r.json(); }).then(function (j) {
        msg.className = 'az-c-msg ' + (j.ok ? 'ok' : 'no'); msg.textContent = j.msg; env.disabled = false;
        if (j.ok) { f.email.value = ''; f.boletin.checked = false; }
      }).catch(function () { msg.className = 'az-c-msg no'; msg.textContent = 'No se pudo enviar ahora mismo. Inténtalo en unos minutos.'; env.disabled = false; });
    });
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(document, window);

/* Google Tag Manager GTM-TKTFZ28N (24/11/2026, pedido de Adrián). Con modo de consentimiento: en el Espacio Económico Europeo,
   Reino Unido y Suiza todo empieza denegado hasta que la persona acepta en el aviso de cookies de Google (el mismo de AdSense).
   No se carga en las páginas con datos personales o sensibles: admin, Mi AURZANE, el portal y los informes de OVP y el aula de LEARN.
   Además avisa a GTM de lo que importa medir: test terminado, alta en el boletín y clics en enlaces de libros, cursos y patrocinadores. */
(function (d, w, l) {
  var h = l.hostname, p = l.pathname;
  if (/\/(admin|mi-aurzane)(\.html)?/.test(p) || (/^ovp\./.test(h) && p !== '/' && !/^\/(index\.html)?$/.test(p)) || (/^learn\./.test(h) && /^\/(aula|curso\/[^/]+\/leccion)/.test(p))) return;
  if (w.__azGtm) return; w.__azGtm = 1;
  // robots y navegadores automáticos (centros de datos de EE. UU.) no se cuentan: eran el 90 % de las «visitas» de la primera semana
  if (navigator.webdriver || /bot|crawl|spider|slurp|headless|lighthouse|pagespeed|preview|python|curl|wget|phantom|selenium|puppeteer|playwright/i.test(navigator.userAgent || '')) return;
  w.dataLayer = w.dataLayer || [];
  function gtag() { w.dataLayer.push(arguments); }
  w.gtag = w.gtag || gtag;
  gtag('consent', 'default', { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'denied', wait_for_update: 500,
    region: ['AT','BE','BG','HR','CY','CZ','DK','EE','FI','FR','DE','GR','HU','IS','IE','IT','LV','LI','LT','LU','MT','NL','NO','PL','PT','RO','SK','SI','ES','SE','GB','CH'] });
  gtag('consent', 'default', { ad_storage: 'granted', ad_user_data: 'granted', ad_personalization: 'granted', analytics_storage: 'granted' });
  // elección guardada (cookie común a todos los mundos): «todas», «medicion» o «necesarias»
  var elegido = (d.cookie.match(/(?:^|; )az_consent=([a-z]+)/) || [])[1];
  function aplicar(v) {
    var med = v === 'todas' || v === 'medicion' ? 'granted' : 'denied', pub = v === 'todas' ? 'granted' : 'denied';
    gtag('consent', 'update', { analytics_storage: med, ad_storage: pub, ad_user_data: pub, ad_personalization: pub });
  }
  if (elegido) aplicar(elegido);
  w.AurzaneCookies = { abrir: function () { banner(true); } };
  function banner(forzar) {
    if (d.getElementById('azCk')) return;
    var b = d.createElement('div'); b.id = 'azCk'; b.setAttribute('role', 'dialog'); b.setAttribute('aria-label', 'Cookies');
    b.innerHTML = '<style>#azCk{position:fixed;left:16px;right:16px;bottom:16px;z-index:99999;max-width:560px;margin-left:auto;background:#12251F;color:#F6F5F0;border-radius:18px;padding:18px 20px;box-shadow:0 20px 50px -20px rgba(0,0,0,.6);font:15px/1.5 "Instrument Sans",system-ui,sans-serif}'
      + '#azCk p{margin:0 0 12px}#azCk a{color:#E2D6BC}#azCk .f{display:flex;flex-wrap:wrap;gap:8px}#azCk button{border:0;border-radius:99px;padding:10px 16px;font:600 14px inherit;cursor:pointer}'
      + '#azCk .si{background:#E2D6BC;color:#12251F}#azCk .med{background:rgba(246,245,240,.14);color:#F6F5F0}#azCk .no{background:transparent;color:#F6F5F0;border:1px solid rgba(246,245,240,.35)}</style>'
      + '<p><b>Cookies en AURZANE.</b> Usamos las necesarias para que la web funcione y, si aceptas, cookies para saber qué páginas sirven (Google Analytics) y para anuncios. <a href="https://aurzane.com/cookies.html">Más información</a></p>'
      + '<div class="f"><button class="si" data-v="todas">Aceptar todas</button><button class="med" data-v="medicion">Solo medición</button><button class="no" data-v="necesarias">Solo necesarias</button></div>';
    b.addEventListener('click', function (e) {
      var v = e.target.getAttribute && e.target.getAttribute('data-v'); if (!v) return;
      d.cookie = 'az_consent=' + v + ';path=/;max-age=' + 60 * 60 * 24 * 180 + ';domain=.aurzane.com;SameSite=Lax;Secure';
      aplicar(v); b.remove();
    });
    (d.body || d.documentElement).appendChild(b);
  }
  if (!elegido) { if (d.body) banner(); else d.addEventListener('DOMContentLoaded', function () { banner(); }); }
  w.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
  var s = d.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-TKTFZ28N';
  (d.head || d.documentElement).appendChild(s);
  // Google Analytics 4 directo (propiedad AURZANE, G-F51LXC431Q): mide aunque el contenedor de GTM esté vacío
  var g = d.createElement('script'); g.async = true; g.src = 'https://www.googletagmanager.com/gtag/js?id=G-F51LXC431Q';
  (d.head || d.documentElement).appendChild(g);
  gtag('js', new Date()); gtag('config', 'G-F51LXC431Q');
  // eventos útiles
  var ev = function (n, x) { try { w.dataLayer.push(Object.assign({ event: n }, x || {})); gtag('event', n, x || {}); } catch (e) {} };
  d.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]'); if (!a) return;
    var u = a.href;
    if (/awin1\.com|amazon\.|amzn\.to|simbye\.com|udemy\.com|coursera\.org|domestika|impact\.com|\/ir\//.test(u)) ev('clic_afiliado', { destino: u.replace(/^https?:\/\//, '').split(/[/?]/)[0], pagina: p });
  }, true);
  var visto = false;
  setInterval(function () { if (!visto && w.__res) { visto = true; ev('test_terminado', { test: p.replace(/\//g, '') || h }); } }, 1500);
  d.addEventListener('submit', function (e) { var f = e.target; if (f && /boletin|suscrib/i.test((f.action || '') + ' ' + (f.id || '') + ' ' + (f.className || ''))) ev('alta_boletin', { pagina: p }); }, true);
})(document, window, location);
