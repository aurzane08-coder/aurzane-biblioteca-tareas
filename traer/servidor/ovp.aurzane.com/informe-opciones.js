/* =====================================================================
   informe-opciones.js — AURZANE OVP
   Membrete y firma del informe. Solo se ofrecen los membretes activos
   (hoy AURZANE y COMIL 12); si el cliente no tiene ninguno, se usa
   AURZANE. La firma por defecto es la del profesional predeterminado
   (Psi. Cl. Adrian Sánchez Samaniego) y se puede cambiar por otro.
   ===================================================================== */
(function(global){
  'use strict';

  var AURZANE_RESPALDO = { id: null, nombre_marca: 'AURZANE', subtitulo: 'MIND · Orientación Vocacional y Profesional', color_acento: '#C7B99B', activo: true };
  var FIRMA_RESPALDO = { id: null, nombre: 'Psi. Cl. Adrian Sánchez Samaniego', titulo: 'Psicólogo Clínico', registro: 'Registro SENESCYT N.º 1033-2023-2618464', es_predeterminado: true };

  var cache = null;

  async function cargar(sb, forzar){
    if(cache && !forzar) return cache;
    var r = await Promise.all([
      sb.from('membretes').select('id,nombre_marca,subtitulo,color_acento,nota_legal,created_at,color_banda,color_texto_banda,institucion,activo,escudo_url,enfoque,firma_nombre,firma_cargo,firma_registro,firma_url').eq('activo', true),
      sb.from('profesionales').select('*').eq('activo', true)
    ]);
    var membretes = (r[0] && r[0].data) || [];
    var profesionales = (r[1] && r[1].data) || [];
    // AURZANE primero, después el resto por nombre.
    membretes.sort(function(a, b){
      if(a.nombre_marca === 'AURZANE') return -1;
      if(b.nombre_marca === 'AURZANE') return 1;
      return String(a.nombre_marca).localeCompare(String(b.nombre_marca), 'es');
    });
    profesionales.sort(function(a, b){
      if(a.es_predeterminado !== b.es_predeterminado) return a.es_predeterminado ? -1 : 1;
      return String(a.nombre).localeCompare(String(b.nombre), 'es');
    });
    cache = { membretes: membretes, profesionales: profesionales };
    return cache;
  }

  function membretePorDefecto(op){
    return (op.membretes || []).filter(function(m){ return m.nombre_marca === 'AURZANE'; })[0] || AURZANE_RESPALDO;
  }
  function profesionalPorDefecto(op){
    var l = op.profesionales || [];
    return l.filter(function(p){ return p.es_predeterminado; })[0] || l[0] || FIRMA_RESPALDO;
  }

  // Devuelve { membrete, profesional } para un cliente. Un membrete
  // inactivo (p. ej. Rocket UP) o inexistente cae en AURZANE.
  async function resolver(sb, cliente){
    var op = await cargar(sb);
    var m = (op.membretes || []).filter(function(x){ return x.id === cliente.membrete_id; })[0] || membretePorDefecto(op);
    var p = (op.profesionales || []).filter(function(x){ return x.id === cliente.profesional_id; })[0] || profesionalPorDefecto(op);
    return { membrete: m, profesional: p, opciones: op };
  }

  function esc(s){
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return { '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[c]; });
  }
  function nombreMembrete(m){
    return m.nombre_marca + (m.subtitulo && m.nombre_marca !== 'AURZANE' ? ' (' + m.subtitulo + ')' : '');
  }

  // Pinta los dos selectores. onCambio({ membrete_id, profesional_id })
  // debe guardar y volver a generar el informe.
  function selector(cont, estado, onCambio){
    var op = estado.opciones;
    var defM = membretePorDefecto(op), defP = profesionalPorDefecto(op);
    // El membrete de un colegio solo llega con su enlace: no se ofrece a otros y quien lo tiene no lo cambia aquí
    var esCole = function(m){ return !!(m && m.codigo); };
    var deColegio = esCole(estado.membrete);
    op = { membretes: (op.membretes || []).filter(function(m){ return deColegio ? m.id === estado.membrete.id : !esCole(m); }), profesionales: op.profesionales };
    cont.innerHTML =
      '<div class="opciones-informe">' +
        '<label class="oi-campo"><span>Membrete</span>' +
          '<select id="oiMembrete">' + op.membretes.map(function(m){
            return '<option value="' + esc(m.id) + '"' + (m.id === estado.membrete.id ? ' selected' : '') + '>' + esc(nombreMembrete(m)) + '</option>';
          }).join('') + '</select></label>' +
        '<label class="oi-campo"><span>Firma de responsabilidad</span>' +
          '<select id="oiFirma">' + op.profesionales.map(function(p){
            return '<option value="' + esc(p.id) + '"' + (p.id === estado.profesional.id ? ' selected' : '') + '>' + esc(p.nombre) + '</option>';
          }).join('') + '</select></label>' +
        '<span class="oi-estado" id="oiEstado" aria-live="polite"></span>' +
      '</div>';
    var sm = cont.querySelector('#oiMembrete'), sp = cont.querySelector('#oiFirma'), st = cont.querySelector('#oiEstado');
    if(op.profesionales.length < 2) sp.disabled = true;
    if(deColegio){ sm.disabled = true; sm.title = 'Tu informe lleva el membrete de tu colegio.'; }
    async function cambiar(){
      sm.disabled = sp.disabled = true;
      st.textContent = 'Guardando…';
      try{
        // AURZANE y el profesional predeterminado se guardan como "sin
        // asignar", así siguen siendo el valor por defecto.
        var mid = sm.value && sm.value !== String(defM.id) ? sm.value : null;
        var pid = sp.value && sp.value !== String(defP.id) ? sp.value : null;
        await onCambio({ membrete_id: mid, profesional_id: pid });
        st.textContent = 'Informe actualizado.';
      }catch(e){
        st.textContent = 'No se pudo guardar. Inténtalo de nuevo en un momento.';
      }finally{
        sm.disabled = deColegio;
        sp.disabled = op.profesionales.length < 2;
      }
    }
    sm.addEventListener('change', cambiar);
    sp.addEventListener('change', cambiar);
  }

  global.OVPOpciones = {
    cargar: cargar, resolver: resolver, selector: selector,
    membretePorDefecto: membretePorDefecto, profesionalPorDefecto: profesionalPorDefecto,
    FIRMA_RESPALDO: FIRMA_RESPALDO, AURZANE_RESPALDO: AURZANE_RESPALDO
  };
})(window);
/* ovp-ayudas-imagen (06/12/2026): texto de banda legible y escudo sin fondo blanco */
(function(g){
  function lin(c){ c /= 255; return c <= .03928 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4); }
  function lum(hex){ var m = /^#?([0-9a-f]{6})$/i.exec(String(hex || '').trim()); if(!m) return null; var n = parseInt(m[1], 16); return .2126 * lin(n >> 16 & 255) + .7152 * lin(n >> 8 & 255) + .0722 * lin(n & 255); }
  function contraste(a, b){ var x = lum(a), y = lum(b); if(x == null || y == null) return 0; return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); }
  g.ovpContraste = contraste;
  // el color guardado vale si se lee bien (4,5:1); si no, blanco o casi negro, el que más contraste
  g.ovpTextoBanda = function(fondo, guardado){
    if(lum(fondo) == null) return guardado || '#192D26';
    if(guardado && contraste(fondo, guardado) >= 4.5) return guardado;
    return contraste(fondo, '#FFFFFF') >= contraste(fondo, '#1A1A1A') ? '#FFFFFF' : '#1A1A1A';
  };
  // quita el fondo blanco o casi blanco que toca los bordes (no el blanco de dentro del escudo) y recorta los márgenes vacíos
  g.ovpLimpiarFondo = function(c){
    try {
      var w = c.width, h = c.height; if(w < 4 || h < 4) return c;
      var x = c.getContext('2d'), d = x.getImageData(0, 0, w, h), p = d.data, n = w * h, i, xx, yy;
      var fondo = new Uint8Array(n);
      for(i = 0; i < n; i++){
        var r = p[i * 4], v = p[i * 4 + 1], b = p[i * 4 + 2], a = p[i * 4 + 3], mn = Math.min(r, v, b), mx = Math.max(r, v, b);
        fondo[i] = a < 16 ? 2 : (mn >= 226 && mx - mn <= 30 ? 1 : 0);
      }
      var borde = 0, claros = 0;
      function mira(k){ borde++; if(fondo[k] === 1) claros++; }
      for(xx = 0; xx < w; xx++){ mira(xx); mira((h - 1) * w + xx); }
      for(yy = 1; yy < h - 1; yy++){ mira(yy * w); mira(yy * w + w - 1); }
      if(claros / borde >= .45){
        var vis = new Uint8Array(n), pila = new Int32Array(n), sp = 0;
        var push = function(k){ if(!vis[k] && fondo[k]){ vis[k] = 1; pila[sp++] = k; } };
        for(xx = 0; xx < w; xx++){ push(xx); push((h - 1) * w + xx); }
        for(yy = 0; yy < h; yy++){ push(yy * w); push(yy * w + w - 1); }
        while(sp){ var k = pila[--sp], kx = k % w; p[k * 4 + 3] = 0; if(kx > 0) push(k - 1); if(kx < w - 1) push(k + 1); if(k >= w) push(k - w); if(k < n - w) push(k + w); }
        for(i = 0; i < n; i++){   // borde suave: los píxeles claros pegados al fondo quitado se vuelven semitransparentes
          if(vis[i]) continue; var ix = i % w;
          if(!((ix > 0 && vis[i - 1]) || (ix < w - 1 && vis[i + 1]) || (i >= w && vis[i - w]) || (i < n - w && vis[i + w]))) continue;
          var m2 = Math.min(p[i * 4], p[i * 4 + 1], p[i * 4 + 2]);
          if(m2 > 170 && Math.max(p[i * 4], p[i * 4 + 1], p[i * 4 + 2]) - m2 < 40) p[i * 4 + 3] = Math.min(p[i * 4 + 3], Math.round(255 * (255 - m2) / 85));
        }
        x.putImageData(d, 0, 0);
      }
      var x0 = w, y0 = h, x1 = -1, y1 = -1;
      for(yy = 0; yy < h; yy++) for(xx = 0; xx < w; xx++) if(p[(yy * w + xx) * 4 + 3] > 12){ if(xx < x0) x0 = xx; if(xx > x1) x1 = xx; if(yy < y0) y0 = yy; if(yy > y1) y1 = yy; }
      if(x1 < 0) return c;
      x0 = Math.max(0, x0 - 2); y0 = Math.max(0, y0 - 2); x1 = Math.min(w - 1, x1 + 2); y1 = Math.min(h - 1, y1 + 2);
      if(x0 === 0 && y0 === 0 && x1 === w - 1 && y1 === h - 1) return c;
      var o = document.createElement('canvas'); o.width = x1 - x0 + 1; o.height = y1 - y0 + 1;
      o.getContext('2d').drawImage(c, x0, y0, o.width, o.height, 0, 0, o.width, o.height);
      return o;
    } catch(e){ return c; }   // imagen de otra web sin permiso para leerla: se deja como está
  };
})(window);
/* /ovp-ayudas-imagen */
