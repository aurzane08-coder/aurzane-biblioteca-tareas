/* AURZANE MIND · «Mi evolución» y panel «Mi MIND» (28/12/2026).
   Guarda cada resultado de los tests SOLO en este navegador (localStorage, clave az-mind-hist), dibuja la evolución
   debajo del resultado y rellena la página /mi-mind/ (o /en/my-mind/). No envía nada a ningún servidor. */
(function (w, d) {
  var K = 'az-mind-hist';
  var EN = (d.documentElement.lang || '').slice(0, 2) === 'en';
  var T = EN ? {
    evo: 'My progress', una: 'This is your first result for this test. Take it again in two weeks to see how it changes.',
    ver: 'See all my results in My MIND', prev: 'since last time', igual: 'Same score as last time',
    vacio: 'You have no saved results yet.', vacioP: 'Take any test: your result is saved only on this device and appears here, with a chart of how it changes.',
    repetir: 'Take it again', ultimo: 'Last result', veces: function (n) { return n === 1 ? 'Done once' : 'Done ' + n + ' times'; },
    ejs: 'Guided exercises you have done', ejsN: function (n) { return n === 1 ? 'once' : n + ' times'; },
    borrar: 'Delete my results', borrarQ: 'This deletes every saved result on this device. It cannot be undone.', si: 'Yes, delete', no: 'Cancel',
    borrado: 'Your results have been deleted.', bajar: 'Download my results', consejo: 'Tip: repeat each test every two to four weeks, at a similar time of day. Changes of one or two points are normal.',
    mi: 'My MIND', mipath: '/en/my-mind/', tests: 'Tests you can take', dia: 'en-GB'
  } : {
    evo: 'Mi evolución', una: 'Es tu primer resultado en este test. Repítelo dentro de dos semanas para ver cómo cambia.',
    ver: 'Ver todos mis resultados en Mi MIND', prev: 'desde la vez anterior', igual: 'Misma puntuación que la vez anterior',
    vacio: 'Todavía no tienes resultados guardados.', vacioP: 'Haz cualquier test: tu resultado se guarda solo en este dispositivo y aparece aquí, con una gráfica de cómo cambia.',
    repetir: 'Repetir el test', ultimo: 'Último resultado', veces: function (n) { return n === 1 ? 'Hecho una vez' : 'Hecho ' + n + ' veces'; },
    ejs: 'Ejercicios guiados que has hecho', ejsN: function (n) { return n === 1 ? 'una vez' : n + ' veces'; },
    borrar: 'Borrar mis resultados', borrarQ: 'Se borrarán todos los resultados guardados en este dispositivo. No se puede deshacer.', si: 'Sí, borrar', no: 'Cancelar',
    borrado: 'Tus resultados se han borrado.', bajar: 'Descargar mis resultados', consejo: 'Consejo: repite cada test cada dos a cuatro semanas, a una hora parecida del día. Cambios de uno o dos puntos son normales.',
    mi: 'Mi MIND', mipath: '/mi-mind/', tests: 'Tests que puedes hacer', dia: 'es-ES'
  };
  var EJ = { 'atencion-a-la-respiracion': 'Meditación de la respiración', 'coherencia-cardiaca': 'Coherencia cardiaca', 'escaneo-corporal': 'Escaneo corporal',
    'lugar-seguro': 'Visualización del lugar seguro', 'pausa-de-autocompasion': 'Pausa de autocompasión', 'relajacion-muscular-progresiva': 'Relajación muscular progresiva',
    'respiracion-4-7-8': 'Respiración 4-7-8', 'respiracion-alterna': 'Respiración alterna', 'respiracion-cuadrada': 'Respiración cuadrada',
    'respiracion-diafragmatica': 'Respiración diafragmática', 'suspiro-ciclico': 'Suspiro cíclico', 'tecnica-5-4-3-2-1': 'Técnica 5-4-3-2-1', 'tecnica-stop': 'Técnica STOP' };
  var COL = { ok: '#2457B0', medio: '#7A5B00', mal: '#A84B0C' }, TIN = { ok: '#A9C6F5', medio: '#F2D06B', mal: '#F5A05A' };
  function cargar() { try { return JSON.parse(localStorage.getItem(K) || '{}') || {}; } catch (e) { return {}; } }
  function guardarT(h) { try { localStorage.setItem(K, JSON.stringify(h)); } catch (e) {} }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function num(v) { return parseFloat(String(v).replace(',', '.')); }
  function fecha(iso, corta) { var f = new Date(iso); return f.toLocaleDateString(T.dia, corta ? { day: '2-digit', month: '2-digit' } : { day: 'numeric', month: 'long', year: 'numeric' }); }
  function fmt(v) { return (Math.round(v * 10) / 10).toLocaleString(T.dia); }

  // Gráfica SVG: umbrales de cada nivel en línea discontinua, área con degradado y curva suave con brillo
  var GID = 0;
  function grafica(t, alto) {
    var r = t.r.slice(-12), W = 640, H = alto || 190, ml = 30, mr = 16, mt = 20, mb = 26, min = t.min, max = t.max, id = 'azg' + (++GID);
    var u = r[r.length - 1], c = COL[u.c] || '#2457B0';
    var X = function (i) { return r.length === 1 ? (ml + (W - ml - mr) / 2) : ml + i * (W - ml - mr) / (r.length - 1); };
    var Y = function (v) { return mt + (1 - (v - min) / ((max - min) || 1)) * (H - mt - mb); };
    var P = r.map(function (p, i) { return [X(i), Y(p.v)]; });
    function curva(pts) {
      if (pts.length < 2) return '';
      var dd = 'M' + pts[0][0] + ',' + pts[0][1];
      for (var i = 0; i < pts.length - 1; i++) {
        var p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
        dd += ' C' + (p1[0] + (p2[0] - p0[0]) / 6) + ',' + (p1[1] + (p2[1] - p0[1]) / 6) + ' ' + (p2[0] - (p3[0] - p1[0]) / 6) + ',' + (p2[1] - (p3[1] - p1[1]) / 6) + ' ' + p2[0] + ',' + p2[1];
      }
      return dd;
    }
    var s = '<svg class="az-evo-g" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(T.evo + ': ' + t.titulo) + '"><defs>' +
      '<linearGradient id="' + id + 'a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + c + '" stop-opacity=".32"/><stop offset="1" stop-color="' + c + '" stop-opacity="0"/></linearGradient>' +
      '<filter id="' + id + 'b" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4"/></filter></defs>';
    (t.niveles || []).forEach(function (n, k) {
      if (k === 0) return;
      var y = Y(n[0] - 0.5);
      s += '<line x1="' + ml + '" x2="' + (W - mr) + '" y1="' + y + '" y2="' + y + '" stroke="' + (COL[n[2]] || '#6B5E40') + '" stroke-opacity=".35" stroke-dasharray="3 5"/>' +
        '<text x="' + (W - mr) + '" y="' + (y - 5) + '" text-anchor="end" font-size="10" letter-spacing=".02em" fill="' + (COL[n[2]] || '#6B5E40') + '" opacity=".85">' + esc(n[3]) + '</text>';
    });
    s += '<text x="' + (ml - 8) + '" y="' + (Y(max) + 4) + '" text-anchor="end" font-size="10" fill="currentColor" opacity=".5">' + fmt(max) + '</text>';
    s += '<text x="' + (ml - 8) + '" y="' + (Y(min) + 4) + '" text-anchor="end" font-size="10" fill="currentColor" opacity=".5">' + fmt(min) + '</text>';
    if (P.length > 1) {
      var cv = curva(P);
      s += '<path d="' + cv + ' L' + P[P.length - 1][0] + ',' + Y(min) + ' L' + P[0][0] + ',' + Y(min) + ' Z" fill="url(#' + id + 'a)"/>';
      s += '<path d="' + cv + '" fill="none" stroke="' + c + '" stroke-width="6" stroke-opacity=".35" filter="url(#' + id + 'b)"/>';
      s += '<path d="' + cv + '" fill="none" stroke="' + c + '" stroke-width="2.6" stroke-linecap="round"/>';
    }
    r.forEach(function (p, i) {
      var cc = COL[p.c] || '#2457B0', ul = i === r.length - 1;
      if (ul) s += '<circle cx="' + P[i][0] + '" cy="' + P[i][1] + '" r="13" fill="' + cc + '" opacity=".16"/>';
      s += '<circle cx="' + P[i][0] + '" cy="' + P[i][1] + '" r="' + (ul ? 6.5 : 5) + '" fill="#fff" stroke="' + cc + '" stroke-width="3"/>';
      s += '<text x="' + P[i][0] + '" y="' + (P[i][1] - 14) + '" text-anchor="middle" font-size="' + (ul ? 13 : 11) + '" font-weight="700" fill="' + cc + '">' + fmt(p.v) + '</text>';
      s += '<text x="' + P[i][0] + '" y="' + (H - 6) + '" text-anchor="middle" font-size="10" fill="currentColor" opacity=".55">' + fecha(p.f, true) + '</text>';
    });
    return s + '</svg>';
  }
  function cambio(t) {
    var r = t.r; if (r.length < 2) return '';
    var dlt = r[r.length - 1].v - r[r.length - 2].v;
    return dlt === 0 ? T.igual : (dlt > 0 ? '+' : '') + fmt(dlt) + ' ' + T.prev;
  }

  // 1. En las páginas de test: guarda el resultado y muestra «Mi evolución»
  // TDAH (ASRS v1.1): no usa CFG; se leen del resultado las respuestas en zona sombreada (atención de 4 e impulso de 2)
  function cfgTdah() {
    if (!/test-de-tdah/.test(location.pathname)) return null;
    return { clave: 'tdah', titulo: 'Test de TDAH en adultos · ASRS v1.1', min: 0, max: 6,
      niveles: [[0, 3, 'ok', 'Poco compatible'], [4, 6, 'mal', 'Compatible con TDAH']],
      leer: function () {
        var t = (d.getElementById('detalle') || {}).textContent || '';
        var a = t.match(/(\d+)\s*de\s*4/), b = t.match(/(\d+)\s*de\s*2/);
        if (!a || !b) return null;
        var v = +a[1] + +b[1];
        return { valor: v, nivel: v >= 4 ? 'Compatible con TDAH' : 'Poco compatible' };
      } };
  }
  function enTest() {
    var C = w.CFG || cfgTdah();
    if (!C || !d.getElementById('resultado')) return;
    var ult = '';
    function registrar() {
      if (!d.body.classList.contains('hecho')) return;
      var res = C.leer ? C.leer() : w.__res; if (!res) return;
      var v = num(res.valor); if (isNaN(v)) return;
      var nv = d.getElementById('nivel'), c = nv ? ((nv.className.match(/\b(ok|medio|mal)\b/) || [])[1] || '') : '';
      if (!c) { var m = (C.niveles || []).filter(function (x) { return v >= x[0] && v <= x[1] + 0.0001; })[0]; c = m ? m[2] : ''; }
      var firma = v + '|' + c; if (firma === ult) return; ult = firma;
      var h = cargar(), k = C.clave || location.pathname, ahora = new Date().toISOString();
      var t = h[k] || { r: [] };
      t.titulo = C.titulo || d.title; t.url = location.pathname; t.min = C.min || 0; t.max = C.max; t.niveles = (C.niveles || []).map(function (n) { return [n[0], n[1], n[2], n[3]]; });
      var u = t.r[t.r.length - 1];
      var rec = { f: ahora, v: v, n: res.nivel || '', c: c };
      if (u && (Date.now() - new Date(u.f).getTime()) < 30 * 60 * 1000) t.r[t.r.length - 1] = rec; else t.r.push(rec);   // la misma sesión cuenta una vez
      t.r = t.r.slice(-60); h[k] = t; guardarT(h);
      pintar(t);
    }
    function pintar(t) {
      var caja = d.getElementById('az-evo');
      if (!caja) {
        caja = d.createElement('div'); caja.id = 'az-evo'; caja.className = 'az-evo';
        var det = d.getElementById('detalle'); (det && det.parentNode ? det.parentNode : d.getElementById('resultado')).insertBefore(caja, det ? det.nextSibling : null);
      }
      caja.innerHTML = '<h3>' + T.evo + '</h3>' + (t.r.length < 2 ? '<p>' + T.una + '</p>' : '<p><b>' + esc(cambio(t)) + '</b></p>') +
        (t.r.length ? grafica(t, 170) : '') + '<a class="az-evo-btn" href="' + T.mipath + '">' + T.ver + '</a>';
    }
    new MutationObserver(registrar).observe(d.body, { attributes: true, attributeFilter: ['class'] });
    var btn = d.getElementById('calcular'); if (btn) btn.addEventListener('click', function () { setTimeout(registrar, 50); });
  }

  // 2. Página Mi MIND
  function panel() {
    var el = d.getElementById('az-mimind'); if (!el) return;
    var h = cargar(), ks = Object.keys(h).filter(function (k) { return h[k] && h[k].r && h[k].r.length; });
    ks.sort(function (a, b) { return h[b].r[h[b].r.length - 1].f.localeCompare(h[a].r[h[a].r.length - 1].f); });
    var html = '';
    if (!ks.length) html += '<div class="az-mm-vacio"><b>' + T.vacio + '</b><p>' + T.vacioP + '</p></div>';
    else {
      var tot = ks.reduce(function (a, k) { return a + h[k].r.length; }, 0), ul = h[ks[0]].r[h[ks[0]].r.length - 1].f;
      var dias = Math.max(0, Math.round((Date.now() - new Date(ul).getTime()) / 864e5));
      html += '<div class="az-mm-res"><div><b>' + ks.length + '</b><span>' + (EN ? 'tests done' : 'tests hechos') + '</span></div><div><b>' + tot + '</b><span>' + (EN ? 'saved results' : 'resultados guardados') + '</span></div>' +
        '<div><b>' + (dias === 0 ? (EN ? 'Today' : 'Hoy') : dias) + '</b><span>' + (dias === 0 ? (EN ? 'last result' : 'último resultado') : (EN ? 'days since the last one' : 'días desde el último')) + '</span></div></div>';
      html += '<p class="az-mm-consejo">' + T.consejo + '</p><div class="az-mm-l">';
      ks.forEach(function (k, i) {
        var t = h[k], u = t.r[t.r.length - 1], c = COL[u.c] || '#2457B0';
        if (t.tipo === 'big5') {
          html += '<article class="az-mm-t az-mm-b5" style="--c:#6A41C4;--cs:#C9B2F7"><div class="az-mm-cab"><div><h3>' + esc(t.titulo) + '</h3><small>' + T.veces(t.r.length) + ' · ' + T.ultimo + ': ' + fecha(u.f) + '</small></div>' +
            '<div class="az-mm-v"><b>' + esc(u.p) + '</b><i>' + (EN ? 'your profile' : 'tu perfil') + '</i></div></div>' + big5Graf(t) + '<a class="az-evo-btn" href="' + esc(t.url) + '">' + T.repetir + '</a></article>';
          return;
        }
        html += '<article class="az-mm-t" style="--c:' + c + ';--cs:' + (TIN[u.c] || '#A9C6F5') + '"><div class="az-mm-cab"><div><h3>' + esc(t.titulo) + '</h3><small>' + T.veces(t.r.length) + ' · ' + T.ultimo + ': ' + fecha(u.f) + '</small></div>' +
          '<div class="az-mm-v"><b>' + fmt(u.v) + '</b><span>/ ' + fmt(t.max) + '</span><i>' + esc(u.n) + '</i></div></div>' +
          (cambio(t) ? '<p class="az-mm-d">' + esc(cambio(t)) + '</p>' : '') + grafica(t, 170) +
          '<a class="az-evo-btn" href="' + esc(t.url) + '">' + T.repetir + '</a></article>';
      });
      html += '</div>';
    }
    // ejercicios guiados (los cuenta cada ejercicio en az-guia-<clave>)
    var ej = [];
    try { for (var i = 0; i < localStorage.length; i++) { var kk = localStorage.key(i); if (/^az-guia-/.test(kk) && !/^az-guia-(voz|son)$/.test(kk)) { var n = parseInt(localStorage.getItem(kk), 10); if (n > 0) ej.push([kk.slice(8), n]); } } } catch (e) {}
    if (ej.length) {
      html += '<h2 class="az-mm-h2">' + T.ejs + '</h2><div class="az-mm-ej">' + ej.map(function (x) {
        var nom = EJ[x[0]]; if (!nom) { nom = x[0].replace(/-/g, ' '); nom = nom.charAt(0).toUpperCase() + nom.slice(1); }
        return '<a href="/ejercicios/' + esc(x[0]) + '/"><b>' + esc(nom) + '</b><span>' + T.ejsN(x[1]) + '</span></a>';
      }).join('') + '</div>';
    }
    // rutas de 7 días (las guarda cada ruta en az-rutas)
    var ru = {}; try { ru = JSON.parse(localStorage.getItem('az-rutas') || '{}') || {}; } catch (e) {}
    var RN = { ansiedad: EN ? 'Anxiety' : 'Ansiedad', sueno: EN ? 'Sleep' : 'Sueño', estres: EN ? 'Stress' : 'Estrés' };
    var rl = Object.keys(ru).filter(function (k) { return RN[k] && Object.keys(ru[k]).filter(function (x) { return /^d\d$/.test(x); }).length; });
    if (rl.length) {
      html += '<h2 class="az-mm-h2">' + (EN ? '7-day routes' : 'Rutas de 7 días') + '</h2><div class="az-mm-ej">' + rl.map(function (k) {
        var n = Object.keys(ru[k]).filter(function (x) { return /^d\d$/.test(x); }).length;
        return '<a href="/rutas/' + k + '/"><b>' + RN[k] + '</b><span>' + n + (EN ? ' of 7 days' : ' de 7 días') + (n >= 7 ? (EN ? ', completed' : ', completada') : '') + '</span></a>';
      }).join('') + '</div>';
    }
    if (ks.length) html += '<div class="az-mm-acc"><button type="button" id="azMmBajar">' + T.bajar + '</button><button type="button" id="azMmBorrar" class="sec">' + T.borrar + '</button><div id="azMmConf" hidden><p>' + T.borrarQ + '</p><button type="button" id="azMmSi">' + T.si + '</button><button type="button" id="azMmNo" class="sec">' + T.no + '</button></div><p id="azMmMsg" role="status"></p></div>';
    el.innerHTML = html;
    var $ = function (id) { return d.getElementById(id); };
    if ($('azMmBajar')) $('azMmBajar').onclick = function () {
      var b = new Blob([JSON.stringify(cargar(), null, 1)], { type: 'application/json' }), a = d.createElement('a');
      a.href = URL.createObjectURL(b); a.download = 'mis-resultados-aurzane-mind.json'; a.click();
    };
    if ($('azMmBorrar')) $('azMmBorrar').onclick = function () { $('azMmConf').hidden = false; };
    if ($('azMmNo')) $('azMmNo').onclick = function () { $('azMmConf').hidden = true; };
    if ($('azMmSi')) $('azMmSi').onclick = function () { try { localStorage.removeItem(K); } catch (e) {} panel(); var m = $('azMmMsg'); if (m) m.textContent = T.borrado; };
  }

  // 3. Test de personalidad: guarda cada resultado (aurzane-big5-ultimo) con sus cinco rasgos
  var RAS = [['E', EN ? 'Extraversion' : 'Extraversión', '#A84B0C'], ['A', EN ? 'Agreeableness' : 'Amabilidad', '#2f6b5a'], ['C', EN ? 'Conscientiousness' : 'Responsabilidad', '#2457B0'],
    ['S', EN ? 'Stability' : 'Estabilidad', '#6B5E40'], ['O', EN ? 'Openness' : 'Apertura', '#6A41C4']];
  function big5Guardar() {
    if (!w.__big5) return;
    var hs; try { hs = JSON.parse(localStorage.getItem('aurzane-big5-ultimo') || 'null'); } catch (e) { hs = null; }
    if (!hs) return;
    var res = w.__big5.deHash(hs); if (!res) return;
    var h = cargar(), t = h.personalidad || { tipo: 'big5', r: [] };
    t.tipo = 'big5'; t.titulo = EN ? 'Personality test · Big Five' : 'Test de personalidad · Cinco Grandes'; t.url = '/test-de-personalidad/'; t.min = 0; t.max = 100;
    var u = t.r[t.r.length - 1];
    if (u && u.h === hs) return;
    var PF = { EA: 'Fogata', EC: 'Timón', ES: 'Sol', EO: 'Cometa', AC: 'Raíz', AS: 'Remanso', AO: 'Puente', CS: 'Faro', CO: 'Telescopio', SO: 'Horizonte', PRISMA: 'Prisma' };
    var nom = PF[res.perfil] || res.perfil;
    t.r.push({ f: new Date().toISOString(), h: hs, ras: res.rasgos, p: nom, ver: res.v });
    t.r = t.r.slice(-30); h.personalidad = t; guardarT(h);
    var caja = d.getElementById('az-evo'), dest = d.getElementById('listaRasgos');
    if (dest && dest.parentNode) {
      if (!caja) { caja = d.createElement('div'); caja.id = 'az-evo'; caja.className = 'az-evo'; dest.parentNode.insertBefore(caja, dest.nextSibling); }
      caja.innerHTML = '<h3>' + T.evo + '</h3><p>' + (t.r.length < 2 ? T.una : (EN ? 'How your five traits have changed.' : 'Cómo han cambiado tus cinco rasgos.')) + '</p>' + big5Graf(t) + '<a class="az-evo-btn" href="' + T.mipath + '">' + T.ver + '</a>';
    }
  }
  function big5Graf(t) {
    var r = t.r.slice(-8), u = r[r.length - 1];
    if (r.length < 2) {   // un solo resultado: barras de los cinco rasgos
      return '<div class="az-b5">' + RAS.map(function (x) {
        var v = u.ras[x[0]] || 0;
        return '<div><span>' + x[1] + '</span><i><b style="width:' + v + '%;background:' + x[2] + '"></b></i><em style="color:' + x[2] + '">' + v + '</em></div>';
      }).join('') + '</div>';
    }
    var W = 640, H = 200, ml = 30, mr = 130, mt = 14, mb = 26;
    var X = function (i) { return ml + i * (W - ml - mr) / (r.length - 1); }, Y = function (v) { return mt + (1 - v / 100) * (H - mt - mb); };
    var s = '<svg class="az-evo-g" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(t.titulo) + '">';
    [0, 50, 100].forEach(function (g) { s += '<line x1="' + ml + '" x2="' + (W - mr) + '" y1="' + Y(g) + '" y2="' + Y(g) + '" stroke="currentColor" stroke-opacity=".12" stroke-dasharray="3 5"/><text x="' + (ml - 8) + '" y="' + (Y(g) + 4) + '" text-anchor="end" font-size="10" fill="currentColor" opacity=".5">' + g + '</text>'; });
    var et = [];
    RAS.forEach(function (x) {
      var pts = r.map(function (p, i) { return X(i) + ',' + Y(p.ras[x[0]] || 0); });
      s += '<polyline fill="none" stroke="' + x[2] + '" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" points="' + pts.join(' ') + '"/>';
      var lv = u.ras[x[0]] || 0;
      s += '<circle cx="' + X(r.length - 1) + '" cy="' + Y(lv) + '" r="4.5" fill="#fff" stroke="' + x[2] + '" stroke-width="2.5"/>';
      et.push({ y: Y(lv) + 4, t: lv + ' ' + x[1], c: x[2] });
    });
    et.sort(function (a, b) { return a.y - b.y; });   // etiquetas sin pisarse: al menos 14 px entre una y otra
    for (var q = 1; q < et.length; q++) if (et[q].y - et[q - 1].y < 14) et[q].y = et[q - 1].y + 14;
    var exc = et.length ? et[et.length - 1].y - (H - mb + 4) : 0;
    if (exc > 0) et.forEach(function (e2) { e2.y -= exc; });
    et.forEach(function (e2) { s += '<text x="' + (W - mr + 10) + '" y="' + e2.y + '" font-size="11" font-weight="700" fill="' + e2.c + '">' + esc(e2.t) + '</text>'; });
    r.forEach(function (p, i) { s += '<text x="' + X(i) + '" y="' + (H - 6) + '" text-anchor="middle" font-size="10" fill="currentColor" opacity=".55">' + fecha(p.f, true) + '</text>'; });
    return s + '</svg>';
  }
  function enBig5() {
    if (!/test-de-personalidad/.test(location.pathname)) return;
    big5Guardar(); setInterval(big5Guardar, 2000);
  }
  function estilo() {
    if (d.getElementById('az-evo-css')) return;
    var st = d.createElement('style'); st.id = 'az-evo-css';
    st.textContent = '.az-evo{margin:18px 0 22px;padding:18px;border-radius:16px;background:rgba(169,198,245,.18);border:1px solid rgba(169,198,245,.6);color:#2457B0}' +
      '.az-evo h3{margin:0 0 4px;font-size:1.2rem}.az-evo p{margin:0;font-size:.9rem;opacity:.85}.az-evo-g{width:100%;height:auto;display:block;margin:10px 0 8px}' +
      '.az-evo-btn{display:inline-flex;align-items:center;min-height:40px;padding:8px 18px;border-radius:999px;background:#2457B0;color:#fff!important;font-weight:700;font-size:.88rem;text-decoration:none}' +
      '[data-tema="oscuro"] .az-evo{color:#A9C6F5}' +
      '.az-b5{display:grid;gap:10px;margin:14px 0 12px}.az-b5 div{display:grid;grid-template-columns:150px 1fr 40px;align-items:center;gap:10px}.az-b5 span{font-size:.85rem;font-weight:700;color:var(--text,#1f2421)}' +
      '.az-b5 i{display:block;height:10px;border-radius:99px;background:rgba(127,127,127,.15);overflow:hidden}.az-b5 i b{display:block;height:100%;border-radius:99px}.az-b5 em{font-style:normal;font-weight:700;text-align:right}' +
      '.az-mm-b5 .az-mm-v b{font-size:1.9rem}';
    d.head.appendChild(st);
  }
  function iniciar() { estilo(); enTest(); enBig5(); panel(); }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', iniciar); else iniciar();
})(window, document);
