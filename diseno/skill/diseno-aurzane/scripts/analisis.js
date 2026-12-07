/* Análisis de diseño de una página de AURZANE (contraste, subrayados, rayas, botones, imágenes).
   Lo usa revisar_diseno.py y también se puede pegar tal cual en el navegador (Claude in Chrome: javascript_tool) para revisar la web real:
   (FUNCION)() devuelve un objeto con los avisos. */
() => {
  const out = {contraste: [], subrayados: [], rayas: [], pequenos: [], vacios: [], imagenes: [], desborde: 0};
  const vis = el => { const d = el.closest('details:not([open])'); if (d && !el.closest('summary')) return false;
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  const rgb = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
  const mezcla = (a, b) => ({r: a.r * a.a + b.r * (1 - a.a), g: a.g * a.a + b.g * (1 - a.a), b: a.b * a.a + b.b * (1 - a.a), a: 1});
  function fondo(el) {   // color de fondo real, o 'imagen' si el texto va sobre una foto o degradado
    const capas = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== 'none') return 'imagen';
      // foto posicionada detrás (img absoluta en un antecesor, como las portadas con foto)
      if (e !== el && e.querySelector && [...e.children].some(c => c.tagName === 'IMG' && getComputedStyle(c).position === 'absolute' && vis(c))) return 'imagen';
      const c = rgb(s.backgroundColor); if (c && c.a > 0) { capas.push(c); if (c.a >= 1) break; }
    }
    let base = {r: 255, g: 255, b: 255, a: 1};
    for (let i = capas.length - 1; i >= 0; i--) base = mezcla(capas[i], base);
    return base;
  }
  const textoPropio = el => [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
  const sel = el => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id; else if (el.classList.length) s += '.' + [...el.classList].slice(0, 2).join('.'); return s; };
  const todos = [...document.querySelectorAll('body *')];
  for (const el of todos) {
    if (!vis(el)) continue;
    const t = textoPropio(el), s = getComputedStyle(el);
    if (t.length >= 2 && /[\p{L}\p{N}]/u.test(t)) {
      const c = rgb(s.color), f = fondo(el);
      if (c && f !== 'imagen') {
        const col = c.a < 1 ? mezcla(c, f) : c, L1 = lum(col), L2 = lum(f), ratio = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
        const tam = parseFloat(s.fontSize), negrita = +s.fontWeight >= 700, grande = tam >= 24 || (tam >= 18.66 && negrita);
        const min = grande ? 3 : 4.5;
        if (ratio < min) out.contraste.push({el: sel(el), texto: t.slice(0, 60), ratio: Math.round(ratio * 100) / 100, minimo: min,
          color: s.color, fondo: `rgb(${Math.round(f.r)},${Math.round(f.g)},${Math.round(f.b)})`, y: Math.round(el.getBoundingClientRect().top + scrollY)});
      }
      if (/—/.test(t)) out.rayas.push({el: sel(el), texto: t.slice(0, 80)});
      const sub = (s.textDecorationLine || '').includes('underline');
      const enlace = el.closest('a');
      if (sub && !enlace) out.subrayados.push({el: sel(el), texto: t.slice(0, 60), motivo: 'subrayado sin ser enlace'});
      if (sub && enlace && (el.closest('button,.btn,[class*=card],[class*=tarjeta],nav,header') )) out.subrayados.push({el: sel(el), texto: t.slice(0, 60), motivo: 'enlace subrayado dentro de botón, tarjeta o menú'});
    }
    if (el.matches('a,button,[role=button],input[type=checkbox],input[type=radio],select')) {
      const r = el.getBoundingClientRect();
      if ((r.width < 32 || r.height < 32) && !el.closest('p,li,small')) out.pequenos.push({el: sel(el), texto: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 40), ancho: Math.round(r.width), alto: Math.round(r.height)});
      if (!(el.innerText || '').trim() && !el.getAttribute('aria-label') && !el.getAttribute('title') && !el.querySelector('img[alt]:not([alt=""])') && el.tagName !== 'SELECT' && el.tagName !== 'INPUT')
        out.vacios.push({el: sel(el)});
    }
  }
  for (const im of document.images) {
    if (!vis(im)) continue;
    out.imagenes.push({src: im.currentSrc || im.src, rota: im.complete && im.naturalWidth === 0, y: Math.round(im.getBoundingClientRect().top + scrollY), ancho: Math.round(im.getBoundingClientRect().width)});
  }
  for (const el of todos) { if (!vis(el)) continue; const b = getComputedStyle(el).backgroundImage; const m = b && b.match(/url\(["']?([^"')]+)/); if (m) out.imagenes.push({src: m[1], rota: false, y: Math.round(el.getBoundingClientRect().top + scrollY), ancho: Math.round(el.getBoundingClientRect().width), fondo: true}); }
  out.desborde = Math.max(0, document.documentElement.scrollWidth - innerWidth);
  out.alto = document.documentElement.scrollHeight;
  return out;
}
