/* Resumen corto de la revisión de diseño de la página abierta (para revisar la web real desde el navegador).
   Uso: (0,eval)(await (await fetch(RAW + 'diseno/resumen_vivo.js')).text()) devuelve una promesa con el JSON. */
(async () => {
  const RAW = 'https://raw.githubusercontent.com/aurzane08-coder/aurzane-biblioteca-tareas/main/';
  const src = await (await fetch(RAW + 'diseno/skill/diseno-aurzane/scripts/analisis.js?' + Date.now())).text();
  const f = (0, eval)('(' + src.replace(/^\/\*[\s\S]*?\*\/\s*/, '') + ')'); const r = f(); const c = {};
  r.imagenes.forEach(i => { const m = /photo-([0-9a-f]+-[0-9a-f]+)/.exec(i.src || ''); const k = m ? m[1] : (i.src || '').split('?')[0]; c[k] = (c[k] || 0) + 1; });
  return JSON.stringify({u: location.host + location.pathname,
    planas: r.secciones.filter(s => s.veredicto == 'plana').map(s => (s.titulo || s.el).slice(0, 35)),
    rep: Object.entries(c).filter(e => e[1] > 1).map(e => e[0].slice(-30)), rotas: r.imagenes.filter(i => i.rota).map(i => i.src.slice(-50)),
    contraste: r.contraste.slice(0, 3).map(x => x.texto.slice(0, 35) + ' ' + x.ratio), sub: r.subrayados.slice(0, 3).map(x => (x.texto || '').slice(0, 30)),
    rayas: r.rayas.slice(0, 2).map(x => x.texto.slice(0, 50)), vacios: r.vacios.length, anclas: r.anclasRotas.slice(0, 3), muertos: r.enlacesMuertos.slice(0, 3),
    relleno: r.relleno.slice(0, 2), espacio: r.espacio.length, sw: document.documentElement.scrollWidth, w: innerWidth});
})()
