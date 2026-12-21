/* Análisis de diseño de una página de AURZANE, de arriba abajo.
   Lo usa revisar_diseno.py y también se puede pegar tal cual en el navegador (Claude in Chrome: javascript_tool)
   para revisar la web real: (FUNCION)() devuelve un objeto con el mapa de secciones y los avisos. */
() => {
  const out = {secciones: [], contraste: [], subrayados: [], rayas: [], mayusculas: [], pequenos: [], vacios: [], sinAlt: [],
    imagenes: [], relleno: [], anclasRotas: [], enlacesMuertos: [], inputsPeq: [], fuentes: {}, desborde: 0, espacio: []};
  const W = innerWidth;
  const vis = el => { const d = el.closest('details:not([open])'); if (d && !el.closest('summary')) return false;
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  const rgb = c => { const k = c && c.match(/color\(srgb ([\d.e-]+) ([\d.e-]+) ([\d.e-]+)(?: \/ ([\d.e-]+))?\)/);   // color-mix() da «color(srgb r g b / a)» con valores de 0 a 1
    if (k) return {r: +k[1] * 255, g: +k[2] * 255, b: +k[3] * 255, a: k[4] === undefined ? 1 : +k[4]};
    const m = c && c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
  const sat = c => { const mx = Math.max(c.r, c.g, c.b), mn = Math.min(c.r, c.g, c.b); return mx === 0 ? 0 : (mx - mn) / mx; };
  const mezcla = (a, b) => ({r: a.r * a.a + b.r * (1 - a.a), g: a.g * a.a + b.g * (1 - a.a), b: a.b * a.a + b.b * (1 - a.a), a: 1});
  const hayFotoDetras = e => [...e.children].some(c => (c.tagName === 'IMG' || c.tagName === 'PICTURE' || c.tagName === 'VIDEO') && getComputedStyle(c).position === 'absolute' && vis(c));
  function fondo(el) {   // color de fondo real, o 'imagen' si el texto va sobre foto o degradado
    const capas = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== 'none') return 'imagen';
      if (e !== el && hayFotoDetras(e)) return 'imagen';
      if (e !== el && ['::before', '::after'].some(ps => { const b = getComputedStyle(e, ps).backgroundImage; return b && b !== 'none'; })) return 'imagen';   // foto o degradado puesto con ::before/::after (cabeceras)
      const c = rgb(s.backgroundColor); if (c && c.a > 0) { capas.push(c); if (c.a >= 1) break; }
    }
    let base = {r: 255, g: 255, b: 255, a: 1};
    for (let i = capas.length - 1; i >= 0; i--) base = mezcla(capas[i], base);
    return base;
  }
  const textoPropio = el => [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').replace(/\s+/g, ' ').trim();
  const sel = el => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id; else if (el.classList.length) s += '.' + [...el.classList].slice(0, 2).join('.'); return s; };
  const yDe = el => Math.round(el.getBoundingClientRect().top + scrollY);
  const titulo = el => { const h = el.querySelector('h1,h2,h3,legend,summary,[class*=titulo],[class*=title]'); return ((h && h.innerText) || el.getAttribute('aria-label') || el.innerText || '').trim().split('\n')[0].slice(0, 70); };
  const FUENTES_OK = /bodoni|instrument|manrope|serif|sans-serif|system-ui|material|icon|emoji|monospace/i;
  const fondoPagina = rgb(getComputedStyle(document.body).backgroundColor) || {r: 255, g: 255, b: 255, a: 1};
  const todos = [...document.querySelectorAll('body *')];

  /* 1. Mapa de secciones: cada bloque grande de la página con su veredicto (¿tiene foto, color o es plano?) */
  const esBloque = el => { if (!vis(el)) return false; const r = el.getBoundingClientRect();
    if (r.height < 110 || r.width < W * 0.38) return false;
    if (el.matches('main,body,html,form,ul,ol,table,tbody,tr,nav')) return false;
    return el.matches('section,article,aside,header:not(.az-cab),footer,details,[class*=caja],[class*=panel],[class*=card],[class*=tarjeta],[class*=hero],[class*=bloque],[class*=sec],.page>div,main>div'); };
  const cand = todos.filter(esBloque), candSet = new Set(cand);
  const hijosCand = el => cand.filter(c => c !== el && el.contains(c) && (() => { for (let p = c.parentElement; p && p !== el; p = p.parentElement) if (candSet.has(p)) return false; return true; })());
  // Un bloque que solo envuelve otros bloques apilados (un contenedor de página) se cambia por sus bloques; los que van lado a lado (tarjetas) siguen siendo una sección
  function bajar(el, prof) {
    const hs = hijosCand(el); if (prof > 6 || hs.length < 2) return [el];
    const filas = new Set(hs.map(h => Math.round(h.getBoundingClientRect().top / 40))).size;
    if (new Set(hs.map(h => h.className)).size === 1 && hs.length >= 3 && filas < hs.length) return [el];   // tarjetas repetidas lado a lado (carrusel, rejilla): una sola sección
    const cubre = hs.reduce((a, h) => a + h.getBoundingClientRect().height, 0) / filas / Math.max(1, el.getBoundingClientRect().height) * filas;
    return (filas >= 2 && cubre > 0.55) ? hs.flatMap(h => bajar(h, prof + 1)) : [el];
  }
  const raices = cand.filter(el => { for (let p = el.parentElement; p; p = p.parentElement) if (candSet.has(p)) return false; return true; });
  const bloques = raices.flatMap(r => bajar(r, 0)).sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
  for (const b of bloques) {
    const s = getComputedStyle(b), bg = rgb(s.backgroundColor);
    const fotos = [...b.querySelectorAll('img,picture,video,canvas,[style*="background-image"]')].filter(x => vis(x) && x.getBoundingClientRect().width >= 60 && x.getBoundingClientRect().height >= 50).length
      + ((s.backgroundImage && s.backgroundImage !== 'none') ? 1 : 0)
      + [b, ...b.children].filter(x => ['::before', '::after'].some(ps => /url\(/.test(getComputedStyle(x, ps).backgroundImage || ''))).length;   // fotos puestas con ::before/::after
    let acentos = 0;
    for (const e of b.querySelectorAll('*')) {
      if (!vis(e)) continue; const es = getComputedStyle(e), c1 = rgb(es.backgroundColor), r = e.getBoundingClientRect();
      if (c1 && c1.a > .3 && sat(c1) > .18 && r.width * r.height > 300) { acentos++; continue; }
      if (es.backgroundImage && es.backgroundImage !== 'none' && r.width * r.height > 300) { acentos++; continue; }
      const bl = rgb(es.borderLeftColor); if (bl && parseFloat(es.borderLeftWidth) >= 3 && sat(bl) > .18) acentos++;
      if (acentos > 6) break;
    }
    const franja = ['Left', 'Top'].some(l => { const c = rgb(s['border' + l + 'Color']); return c && parseFloat(s['border' + l + 'Width']) >= 3 && sat(c) > .18; });
    const fondoColor = bg && bg.a > .3 && (sat(bg) > .12 || Math.abs(lum(bg) - lum(fondoPagina)) > .25 || (franja && sat(bg) > .03));
    const r = b.getBoundingClientRect();
    // un panel interior de otro tono (oscuro sobre claro o al revés) que ocupa buena parte del bloque también le da color
    const panel = [...b.querySelectorAll('*')].some(e => { if (!vis(e)) return false; const c = rgb(getComputedStyle(e).backgroundColor), q = e.getBoundingClientRect();
      return c && c.a > .8 && q.width * q.height > r.width * r.height * .2 && Math.abs(lum(c) - lum(fondoPagina)) > .3; });
    const veredicto = fotos ? 'con foto' : (fondoColor || panel) ? 'con fondo de color' : acentos >= 3 ? 'con acentos de color' : 'plana';
    out.secciones.push({el: sel(b), titulo: titulo(b), y: yDe(b), alto: Math.round(r.height), fotos, acentos, veredicto});
  }

  /* 2. Texto: contraste, rayas, mayúsculas, subrayados, relleno y fuentes */
  for (const el of todos) {
    if (!vis(el)) continue;
    const t = textoPropio(el), s = getComputedStyle(el);
    if (t.length >= 2 && /[\p{L}\p{N}]/u.test(t)) {
      const c = rgb(s.color), f = fondo(el);
      if (c && f !== 'imagen') {
        const col = c.a < 1 ? mezcla(c, f) : c, L1 = lum(col), L2 = lum(f), ratio = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
        const tam = parseFloat(s.fontSize), grande = tam >= 24 || (tam >= 18.66 && +s.fontWeight >= 700), min = grande ? 3 : 4.5;
        if (ratio < min) out.contraste.push({el: sel(el), texto: t.slice(0, 60), ratio: Math.round(ratio * 100) / 100, minimo: min, color: s.color,
          fondo: `rgb(${Math.round(f.r)},${Math.round(f.g)},${Math.round(f.b)})`, y: yDe(el)});
      }
      if (/—/.test(t)) out.rayas.push({el: sel(el), texto: t.slice(0, 80), y: yDe(el)});
      if (s.textTransform === 'uppercase' && t.length > 2 && !el.closest('.az-cab,abbr')) out.mayusculas.push({el: sel(el), texto: t.slice(0, 40), y: yDe(el)});
      if (/lorem ipsum|\bundefined\b|\bNaN\b|\[object Object\]|\{\{|\}\}/.test(t)) out.relleno.push({el: sel(el), texto: t.slice(0, 80), y: yDe(el)});
      const fam = s.fontFamily.split(',')[0].replace(/["']/g, '').trim(); if (!FUENTES_OK.test(s.fontFamily)) out.fuentes[fam] = (out.fuentes[fam] || 0) + 1;
    }
    // subrayado: solo vale en un enlace dentro de un párrafo con más texto alrededor
    if ((s.textDecorationLine || '').includes('underline') && (el.innerText || '').trim()) {
      const a = el.closest('a'), p = a && a.closest('p, label, figcaption, blockquote, small');   // 20/12/2026: «Acepto la política de privacidad» también es una frase
      const corrido = p && (p.tagName === 'LABEL' || (p.innerText || '').trim().length > (a.innerText || '').trim().length + 12);
      if (!a) out.subrayados.push({el: sel(el), texto: el.innerText.trim().slice(0, 50), motivo: 'subrayado sin ser enlace', y: yDe(el)});
      else if (!corrido && el === a) out.subrayados.push({el: sel(el), texto: el.innerText.trim().slice(0, 50), motivo: 'enlace subrayado fuera de un párrafo (lista, tarjeta, tabla, menú o botón)', y: yDe(el)});
    }
  }

  /* 3. Botones, enlaces y formularios */
  const ids = new Set([...document.querySelectorAll('[id]')].map(e => e.id));
  for (const el of document.querySelectorAll('a,button,[role=button],input,select,textarea,summary')) {
    if (!vis(el)) continue;
    const r = el.getBoundingClientRect(), txt = (el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('title') || '').trim();
    if (el.matches('a,button,[role=button],summary') && (r.height < 24 || r.width < 24) && !el.closest('p,li,small,td,footer,.az-pie'))   // WCAG 2.2: 24 px mínimo
      out.pequenos.push({el: sel(el), texto: txt.slice(0, 40), ancho: Math.round(r.width), alto: Math.round(r.height), y: yDe(el)});
    // Un enlace decorativo oculto a lectores y al teclado (aria-hidden + tabindex=-1, p. ej. la foto que repite el enlace del título) no cuenta
    if (el.matches('a,button,[role=button]') && !txt && !el.querySelector('img[alt]:not([alt=""]),svg title') && !(el.closest('[aria-hidden=true]') && el.getAttribute('tabindex') === '-1'))
      out.vacios.push({el: sel(el), y: yDe(el)});
    if (el.tagName === 'A') {
      const h = (el.getAttribute('href') || '').trim();
      if (h.startsWith('#') && h.length > 1 && !/[=\/!?]/.test(h) && !ids.has(decodeURIComponent(h.slice(1))))   // #v=todo o #/ruta son rutas internas, no anclas
        out.anclasRotas.push({el: sel(el), href: h, texto: txt.slice(0, 40), y: yDe(el)});
      if ((h === '' || h === '#' || /^javascript:/i.test(h)) && !el.onclick && !el.getAttribute('role') && !el.dataset.acc)
        out.enlacesMuertos.push({el: sel(el), texto: txt.slice(0, 40), href: h || '(vacío)', y: yDe(el)});
    }
    if (W < 600 && el.matches('input:not([type=checkbox]):not([type=radio]):not([type=range]),select,textarea') && parseFloat(getComputedStyle(el).fontSize) < 16)
      out.inputsPeq.push({el: sel(el), tam: getComputedStyle(el).fontSize, y: yDe(el)});
  }

  /* 4. Imágenes */
  for (const im of document.images) {
    if (!vis(im)) continue;
    const r = im.getBoundingClientRect();
    out.imagenes.push({src: im.currentSrc || im.src, rota: im.complete && im.naturalWidth === 0, y: yDe(im), ancho: Math.round(r.width)});
    if (!im.hasAttribute('alt')) out.sinAlt.push({src: (im.currentSrc || im.src).slice(0, 90), y: yDe(im)});
  }
  for (const el of todos) { if (!vis(el)) continue; const b = getComputedStyle(el).backgroundImage; const m = b && b.match(/url\(["']?([^"')]+)/);
    if (m && !/^data:/.test(m[1])) out.imagenes.push({src: m[1], rota: false, y: yDe(el), ancho: Math.round(el.getBoundingClientRect().width), fondo: true}); }

  /* 5. Aprovechamiento del ancho: en pantallas anchas, que el contenido no se quede en una columna estrecha con un gran hueco vacío al lado */
  if (W >= 1100) {
    const main = document.querySelector('main') || document.body, izq = [], der = [];
    for (const el of main.querySelectorAll('h1,h2,h3,p,li,img,a,figure,table,form,.card,[class*=card]')) {
      if (!vis(el) || el.closest('header,nav,footer,dialog,[hidden]')) continue;
      const r = el.getBoundingClientRect(); if (r.width < 40 || r.height < 12) continue;
      izq.push(r.left); der.push(r.right);
    }
    if (der.length >= 8) {
      izq.sort((a, b) => a - b); der.sort((a, b) => a - b);
      const L = izq[Math.floor(izq.length * 0.05)], R = der[Math.floor(der.length * 0.95)];
      const huecoIzq = L, huecoDer = W - R, ancho = R - L;
      const rejilla = !!main.querySelector('[class*=grid],[class*=card],.estante,.scard');
      // hueco de un solo lado (columna lateral vacía) o página de tarjetas en una columna estrecha
      if ((huecoDer - huecoIzq > W * 0.18 && ancho < W * 0.7) || (rejilla && ancho < W * 0.6))
        out.espacio.push({motivo: `el contenido ocupa ${Math.round(ancho)} de ${W} px y deja ${Math.round(huecoDer)} px vacíos a la derecha y ${Math.round(huecoIzq)} a la izquierda`, y: 0});
    }
  }
  out.desborde = Math.max(0, document.documentElement.scrollWidth - W);
  out.alto = document.documentElement.scrollHeight;
  return out;
}
