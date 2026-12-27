/* Canal del colegio (AURZANE OVP, 07/12/2026).
   AurzaneCanal.dece({sb, el, col, cursos, toast})        → panel del colegio (colegio.html)
   AurzaneCanal.estudiante({sb, el, nav, badge, tira, toast, irA, alCambiar}) → portal del estudiante (portal.html)
   Todo pasa por funciones de Supabase que comprueban quién es cada uno (ovp-panel/canal.sql). */
(function () {
  'use strict';
  var E = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  /* Fotos reales del banco de AURZANE (Unsplash), elegidas por tipo */
  var U = 'https://images.unsplash.com/';
  var FOTOS = {
    charla: [['photo-1587825140708-dfaf72ae4b04', 'Alexandre Pellaes'], ['photo-1509062522246-3755977927d7', 'Quilia'], ['photo-1544531585-f14f463149ec', 'Miguel Henriques']],
    feria: [['photo-1523240795612-9a054b0db644', 'Priscilla Du Preez'], ['photo-1562774053-701939374585', 'Michael Marsh'], ['photo-1522202176988-66273c2fd55f', 'Brooke Cagle']],
    beca: [['photo-1607013407627-6ee814329547', 'Leon Wu'], ['photo-1541339907198-e08756dedf3f', 'Pang Yuhao'], ['photo-1525921429624-479b6a26d84d', 'Charles DeLoye']],
    plazo: [['photo-1612367980327-7454a7276aa7', 'Kelly Sikkema'], ['photo-1550592704-6c76defa9985', 'lilartsy'], ['photo-1483546416237-76fd26bbcdd1', 'Jan Kahánek']],
    // accesos rápidos del panel: fotos propias, que nunca coinciden con las de las publicaciones
    rapido_charla: [['photo-1596522354195-e84ae3c98731', 'National Asian Culture Center']], rapido_feria: [['photo-1606761568499-6d2451b23c66', 'Dom Fou']],
    rapido_beca: [['photo-1498079022511-d15614cb1c02', 'Cole Keister']], rapido_plazo: [['photo-1462642109801-4ac2971a3a51', 'Aaron Burden']],
    rapido_aviso: [['photo-1577896851231-70ef18881754', 'National Cancer Institute']],
    portada: [['photo-1594122230689-45899d9e6f69', 'Wan San Yip'], ['photo-1583373834259-46cc92173cb7', 'Camilo Botia'], ['photo-1633734973050-d6499a977c17', 'Emmanuel Offei']],
    tarea: [['photo-1585336261022-680e295ce3fe', 'Liviu C.'], ['photo-1639705124644-d9e8f0ae0cab', 'Derek Prince Ministries'], ['photo-1531087131490-07836ca4341d', 'Trey Gibson']],
    rapido_tarea: [['photo-1496181133206-80ce9b88a853', 'Kari Shea']],
    orienta: [['photo-1758600435260-0ff6e67f42a9', 'Vitaly Gariev'], ['photo-1509029032154-54ba8b3216d4', 'Laurenz Kleinheider']],
    aviso: [['photo-1580582932707-520aed937b7b', 'Ivan Aleksic'], ['photo-1543269865-cbf427effbad', 'Brooke Cagle'], ['photo-1503676260728-1c00da094a0b', 'Element5 Digital']]
  };
  function foto(tipo, i, w) { var L = FOTOS[tipo] || FOTOS.aviso, f = L[(i || 0) % L.length]; return { url: U + f[0] + '?auto=format&fit=crop&w=' + (w || 900) + '&q=70', autor: f[1] }; }

  var I = {
    clip: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5l-8.6 8.6a5.5 5.5 0 01-7.8-7.8l8.6-8.6a3.7 3.7 0 015.2 5.2L9.8 17.5a1.8 1.8 0 01-2.6-2.6l7.9-7.9"/></svg>',
    subir: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5M5 20h14"/></svg>',
    pdf: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/></svg>',
    aviso: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11l18-8v18L3 13z"/><path d="M7 12v5a2 2 0 004 0v-3"/></svg>',
    charla: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0014 0M12 17v5M8 22h8"/></svg>',
    feria: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 21h18M5 21V10M19 21V10M9 21v-6h6v6M2 10l10-7 10 7"/></svg>',
    beca: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 10L12 5 2 10l10 5 10-5z"/><path d="M6 12v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5"/></svg>',
    plazo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2M9 2h6"/></svg>',
    tarea: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1M9 12l2 2 4-4"/></svg>',
    reloj: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    lugar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M12 22s7-6.2 7-12a7 7 0 00-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/></svg>',
    curso: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.5 3-6 7-6s7 2.5 7 6M16 4a3.5 3.5 0 010 7M22 20c0-3-2-5-5-5.7"/></svg>',
    util: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 11v10H3V11zM7 11l4-8a3 3 0 013 3v4h6a2 2 0 012 2.3l-1.3 7A2 2 0 0118.7 21H7"/></svg>',
    ir: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6L9 17l-5-5"/></svg>',
    cal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M12 13v5M9.5 15.5h5"/></svg>',
    enlace: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V7a1 1 0 011-1h5"/></svg>',
    preg: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 01-11.6 7.1L4 20l1-4.6A8 8 0 1121 12z"/><path d="M9.6 9.5a2.5 2.5 0 014.8 1c0 1.6-2.4 2-2.4 3.5M12 16.6v.1"/></svg>',
    candado: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 018 0v4"/></svg>',
    mas: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>',
    lapiz: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z"/></svg>',
    pin: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 3h6l-1 6 4 4H6l4-4zM12 13v8"/></svg>'
  };
  var TIPOS = {
    tarea: { n: 'Tarea', pl: 'Tareas', c: '#8FD9C9', c2: '#0F6B5C', ayuda: 'Algo que deben hacer o entregar en una fecha. Lo marcan como hecho y ves quién falta.' },
    charla: { n: 'Charla', pl: 'Charlas', c: '#A9C6F5', c2: '#2457B0', ayuda: 'Una universidad, un profesional o un exalumno viene a contar algo.' },
    feria: { n: 'Feria', pl: 'Ferias', c: '#DED2BA', c2: '#6C5F43', ayuda: 'Feria de universidades, casa abierta o visita a un campus.' },
    beca: { n: 'Beca', pl: 'Becas', c: '#C9B2F7', c2: '#6A41C4', ayuda: 'Becas, ayudas o programas para seguir estudiando.' },
    plazo: { n: 'Plazo', pl: 'Plazos', c: '#F5A05A', c2: '#A84B0C', ayuda: 'Una fecha límite: inscripciones, exámenes o entrega de papeles.' },
    aviso: { n: 'Aviso', pl: 'Avisos', c: '#E2E0D8', c2: '#6B5E40', ayuda: 'Cualquier otra cosa que tus estudiantes deban saber.' }
  };
  var ORDEN = ['tarea', 'charla', 'feria', 'beca', 'plazo', 'aviso'];
  function vars(tipo) { var t = TIPOS[tipo] || TIPOS.aviso; return '--t:' + t.c + ';--t2:' + t.c2; }
  function iniciales(n) { var p = String(n || '?').trim().split(/\s+/); return ((p[0] || '?')[0] + (p[1] ? p[1][0] : '')).toUpperCase(); }
  var AVC = ['#2457B0', '#6A41C4', '#A84B0C', '#1F6B52', '#6C5F43', '#8A3B5E'];
  function avatar(n) { var h = 0; String(n || '').split('').forEach(function (c) { h = (h * 31 + c.charCodeAt(0)) >>> 0; }); return '<span class="cn-av" style="background:' + AVC[h % AVC.length] + '" aria-hidden="true">' + E(iniciales(n)) + '</span>'; }
  var MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

  function d0(d) { var x = new Date(d); x.setHours(0, 0, 0, 0); return x; }
  function dias(f) { return Math.round((d0(f) - d0(new Date())) / 864e5); }
  function vencido(p) { return p.fecha && new Date(p.fecha).getTime() < Date.now() - 3 * 36e5; }
  // una tarea sin hacer nunca pasa al desplegable de «Ya pasaron»: sigue a la vista, marcada como vencida
  function pasado(p) { return vencido(p) && !(p.tipo === 'tarea' && p.mi_hecho === false); }
  function hora(f) { var d = new Date(f); return (d.getHours() || d.getMinutes()) ? d.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) : ''; }
  function fechaLarga(f) {
    var d = new Date(f), t = d.toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long' }), h = hora(f);
    if (d.getFullYear() !== new Date().getFullYear()) t += ' de ' + d.getFullYear();
    return t + (h ? ', ' + h : '');
  }
  function relativo(p) {
    var n = dias(p.fecha);
    if (p.tipo === 'tarea') {
      if (p.mi_hecho) return 'Hecha';
      if (n < 0) return 'Entrega vencida';
      if (n === 0) return 'Se entrega hoy'; if (n === 1) return 'Se entrega mañana'; return 'Se entrega en ' + n + ' días';
    }
    if (p.tipo === 'plazo') {
      if (n < 0) return 'Plazo cerrado';
      if (n === 0) return 'Cierra hoy'; if (n === 1) return 'Cierra mañana'; return 'Cierra en ' + n + ' días';
    }
    if (n < 0) return 'Ya pasó'; if (n === 0) return 'Hoy'; if (n === 1) return 'Mañana'; if (n < 7) return 'En ' + n + ' días';
    if (n < 14) return 'La semana que viene'; return 'En ' + Math.floor(n / 7) + ' semanas';
  }
  function hace(f) {
    var m = Math.round((Date.now() - new Date(f)) / 6e4);
    if (m < 1) return 'ahora mismo'; if (m < 60) return 'hace ' + m + ' min'; var h = Math.round(m / 60);
    if (h < 24) return 'hace ' + h + ' h'; var d = Math.round(h / 24); if (d < 7) return 'hace ' + d + (d === 1 ? ' día' : ' días');
    return new Date(f).toLocaleDateString('es-ES', { day: 'numeric', month: 'short' });
  }
  function errTxt(e) {
    var m = (e && (e.message || e.msg)) || '';
    if (/fetch|network|Failed/i.test(m)) return 'No hay conexión. Revisa tu internet y vuelve a intentarlo.';
    if (/sin permiso|permission/i.test(m)) return 'No tienes permiso para hacer esto.';
    return m && m.length < 220 ? m : 'No se pudo completar la acción. Inténtalo de nuevo en un momento.';
  }
  /* ----- archivos adjuntos (13/12/2026): material del DECE y entregas de las tareas, en un bucket privado ----- */
  var ADJ_ACEPTA = '.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.odt,.jpg,.jpeg,.png,.webp,.heic,.txt', ADJ_MAX = 10 * 1024 * 1024;
  function tam(b) { return b >= 1048576 ? (Math.round(b / 104857.6) / 10).toString().replace('.', ',') + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB'; }
  function nombreLimpio(n) { return String(n || 'archivo').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '').slice(-80) || 'archivo'; }
  function validarArchivo(f) {
    if (f.size > ADJ_MAX) return '«' + f.name + '» pesa ' + tam(f.size) + ' y el máximo es 10 MB.';
    if (!/\.(pdf|docx?|xlsx?|pptx?|odt|jpe?g|png|webp|heic|txt)$/i.test(f.name)) return '«' + f.name + '» no se admite: sube PDF, Word, Excel, PowerPoint, una foto o un texto.';
    return '';
  }
  async function subirAdj(sb, membrete, pub, clase, file, usuario) {
    var ruta = membrete + '/' + pub + '/' + (clase === 'material' ? 'material' : 'entregas/' + usuario) + '/' + Date.now().toString(36) + '-' + nombreLimpio(file.name);
    var up = await sb.storage.from('canal').upload(ruta, file, { contentType: file.type || undefined, upsert: false });
    if (up.error) throw new Error(/mime|type/i.test(up.error.message || '') ? '«' + file.name + '» no se admite.' : /size|large|exceed/i.test(up.error.message || '') ? '«' + file.name + '» supera los 10 MB.' : 'No se pudo subir «' + file.name + '». Revisa tu conexión e inténtalo de nuevo.');
    var r = await sb.rpc('canal_adjuntar', { p_pub: pub, p_clase: clase, p_ruta: ruta, p_nombre: file.name, p_bytes: file.size });
    if (r.error) { try { await sb.storage.from('canal').remove([ruta]); } catch (e) {} throw new Error(errTxt(r.error)); }
    return r.data;
  }
  async function bajarAdj(sb, ruta, nombre, toast) {
    var r = await sb.storage.from('canal').createSignedUrl(ruta, 120, { download: nombre });
    if (r.error || !r.data) { toast('No se pudo abrir el archivo. Puede que ya no esté.', 'error'); return; }
    var a = document.createElement('a'); a.href = r.data.signedUrl; a.target = '_blank'; a.rel = 'noopener'; document.body.appendChild(a); a.click(); a.remove();
  }
  async function quitarAdj(sb, id) {
    var r = await sb.rpc('canal_adjunto_quitar', { p_id: id });
    if (r.error) throw new Error(errTxt(r.error));
    if (r.data) { try { await sb.storage.from('canal').remove([r.data]); } catch (e) {} }
  }
  function repartirAdj(P, L) {
    (P || []).forEach(function (p) { p._mat = []; p._ent = []; });
    var por = {}; (P || []).forEach(function (p) { por[p.id] = p; });
    (L || []).forEach(function (x) { var p = por[x.pub]; if (p) (x.clase === 'material' ? p._mat : p._ent).push(x); });
  }
  function chipAdj(x, quitar) {
    return '<span class="cn-adj"><button type="button" class="cn-adj-b" data-acc="bajar" data-ruta="' + E(x.ruta) + '" data-nom="' + E(x.nombre) + '" title="Descargar ' + E(x.nombre) + '">' + I.clip + '<span class="n">' + E(x.nombre) + '</span><small>' + tam(x.bytes) + '</small></button>' +
      (quitar ? '<button type="button" class="cn-adj-x" data-acc="quitar-adj" data-adj="' + E(x.id) + '" aria-label="Quitar ' + E(x.nombre) + '">×</button>' : '') + '</span>';
  }
  function bloquear(b, on, txt) { if (!b) return; if (on) { b.dataset.t = b.innerHTML; b.disabled = true; if (txt) b.textContent = txt; } else { b.disabled = false; if (b.dataset.t) b.innerHTML = b.dataset.t; } }

  /* Calendario: Google Calendar o archivo .ics */
  function fechaCal(d) { return new Date(d).toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, ''); }
  function finCal(p) { var d = new Date(p.fecha); return hora(p.fecha) ? new Date(d.getTime() + 2 * 36e5) : new Date(d.getTime() + 864e5); }
  function urlGoogle(p, col) {
    var conHora = !!hora(p.fecha), ini, fin;
    if (conHora) { ini = fechaCal(p.fecha); fin = fechaCal(finCal(p)); }
    else { var d = new Date(p.fecha), f2 = new Date(d.getTime() + 864e5), z = function (x) { return x.getFullYear() + ('0' + (x.getMonth() + 1)).slice(-2) + ('0' + x.getDate()).slice(-2); }; ini = z(d); fin = z(f2); }
    var det = (p.cuerpo || '') + (p.enlace ? '\n\nMás información: ' + p.enlace : '') + '\n\nPublicado por ' + (col || 'tu colegio') + ' en AURZANE OVP.';
    return 'https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + encodeURIComponent(p.titulo) + '&dates=' + ini + '/' + fin +
      '&details=' + encodeURIComponent(det.slice(0, 1400)) + (p.lugar ? '&location=' + encodeURIComponent(p.lugar) : '');
  }
  function descargarIcs(p, col) {
    var esc = function (s) { return String(s || '').replace(/[\\;,]/g, function (c) { return '\\' + c; }).replace(/\n/g, '\\n'); };
    var conHora = !!hora(p.fecha), d = new Date(p.fecha);
    var z = function (x) { return x.getFullYear() + ('0' + (x.getMonth() + 1)).slice(-2) + ('0' + x.getDate()).slice(-2); };
    var L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//AURZANE//Canal del colegio//ES', 'BEGIN:VEVENT', 'UID:' + p.id + '@ovp.aurzane.com', 'DTSTAMP:' + fechaCal(new Date()),
      conHora ? 'DTSTART:' + fechaCal(p.fecha) : 'DTSTART;VALUE=DATE:' + z(d), conHora ? 'DTEND:' + fechaCal(finCal(p)) : 'DTEND;VALUE=DATE:' + z(new Date(d.getTime() + 864e5)),
      'SUMMARY:' + esc(p.titulo), 'DESCRIPTION:' + esc((p.cuerpo || '') + (p.enlace ? '\n' + p.enlace : '') + '\n' + (col || '')), p.lugar ? 'LOCATION:' + esc(p.lugar) : '',
      'BEGIN:VALARM', 'TRIGGER:-P1D', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc(p.titulo), 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR'].filter(Boolean);
    var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([L.join('\r\n')], { type: 'text/calendar;charset=utf-8' }));
    a.download = (p.titulo || 'evento').replace(/[^\wáéíóúñü -]/gi, '').slice(0, 60).trim().replace(/\s+/g, '-') + '.ics';
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 800);
  }

  /* Tarjeta: la misma para estudiante, DECE y vista previa */
  function tarjeta(p, modo, o) {
    o = o || {};
    var t = TIPOS[p.tipo] || TIPOS.aviso, f = foto(p.tipo, p.foto, 900), past = pasado(p);
    var marcas = '';
    if (p.fijada) marcas += '<span class="cn-marca">Fijado</span>';
    if (modo === 'est' && !p.vista) marcas += '<span class="cn-marca nuevo">Nuevo</span>';
    if (modo === 'est' && p.tipo === 'tarea') marcas += p.mi_hecho ? '<span class="cn-marca hecha">Hecha</span>' : vencido(p) ? '<span class="cn-marca vencida">Vencida</span>' : '';
    if (modo === 'dece' && p.retirado) marcas += '<span class="cn-marca">Retirado</span>';
    if (modo === 'dece' && p.curso) marcas += '<span class="cn-marca">' + E(p.curso) + '</span>';
    var ticket = '';
    if (p.fecha) {
      var d = new Date(p.fecha);
      ticket = '<div class="cn-ticket"><div class="dia" aria-hidden="true"><b>' + d.getDate() + '</b><small>' + MES[d.getMonth()] + '</small></div><div class="rel">' + E(relativo(p)) +
        (hora(p.fecha) ? '<small>' + E(hora(p.fecha)) + '</small>' : '') + '</div></div>';
    }
    var meta = '';
    if (p.fecha) meta += '<span>' + I.reloj + E(fechaLarga(p.fecha)) + '</span>';
    if (p.lugar) meta += '<span>' + I.lugar + E(p.lugar) + '</span>';
    if (modo !== 'est' && p.curso) meta += '<span>' + I.curso + 'Solo ' + E(p.curso) + '</span>';
    var largo = (p.cuerpo || '').length > 260 || (p.cuerpo || '').split('\n').length > 5;
    var h = '<article class="cn-card' + (modo === 'est' && o.dest ? ' dest' : '') + (p.fijada ? ' fij' : '') + (p.retirado ? ' ret' : '') + '" data-id="' + E(p.id || '') + '" style="' + vars(p.tipo) + '">' +
      '<div class="cn-foto"><img src="' + f.url + '" alt="" loading="lazy" decoding="async" onerror="this.style.display=\'none\'">' +
      '<span class="cn-tipo" style="background:' + t.c + '">' + (I[p.tipo] || I.aviso) + E(t.n) + '</span>' +
      (marcas ? '<span class="cn-marcas">' + marcas + '</span>' : '') + ticket +
      '<span class="cn-credito">Foto: ' + E(f.autor) + ' / Unsplash</span></div>' +
      '<div class="cn-cuerpo">' + (modo === 'est' && o.dest ? '<p class="cn-prox">' + I[p.tipo] + 'Lo próximo en tu colegio</p>' : '') + '<h3>' + E(p.titulo || 'Título de la publicación') + '</h3>' + (meta ? '<div class="cn-meta">' + meta + '</div>' : '') +
      (p.cuerpo ? '<p class="cn-texto' + (largo && modo !== 'prev' ? ' corto' : '') + '">' + E(p.cuerpo) + '</p>' + (largo && modo !== 'prev' ? '<button type="button" class="cn-mas" data-acc="mas">Leer todo</button>' : '') : '');
    if (p._mat && p._mat.length) h += '<div class="cn-adjs" role="group" aria-label="Archivos de la publicación">' + p._mat.map(function (x) { return chipAdj(x, modo === 'dece'); }).join('') + '</div>';
    if (modo === 'est') h += accionesEst(p, past, o);
    else if (modo === 'dece') h += accionesDece(p, o);
    else h += '<p class="cn-pie">Así lo verán tus estudiantes en su portal.</p>';
    return h + '</div></article>';
  }

  function accionesEst(p, past, o) {
    var a = '';
    if (p.tipo === 'tarea') {
      var ent = p._ent || [];
      a += '<div class="cn-entrega"><p class="cn-entrega-t">' + I.subir + 'Tu entrega' + (ent.length ? ' <span class="cn-num">' + ent.length + '</span>' : '') + '</p>' +
        (ent.length ? '<div class="cn-adjs">' + ent.map(function (x) { return chipAdj(x, true); }).join('') + '</div>' : '<p class="cn-pie" style="margin:0">Sube aquí tu trabajo: PDF, Word, una foto… (hasta 10 MB). Al subirlo, la tarea queda como hecha.</p>') +
        '<label class="cn-b s cn-subir">' + I.subir + (ent.length ? 'Subir otro archivo' : 'Subir mi entrega') + '<input type="file" data-subir="entrega" accept="' + ADJ_ACEPTA + '" multiple></label><p class="cn-msg" data-msg-adj role="status" aria-live="polite"></p></div>';
    }
    a += '<div class="cn-acc">';
    if (p.tipo === 'tarea') a += '<button type="button" class="cn-b s hecho' + (p.mi_hecho ? ' on' : '') + '" data-acc="hecho" aria-pressed="' + !!p.mi_hecho + '">' + I.ir + (p.mi_hecho ? 'Hecha' : 'Marcar como hecha') + '</button>';
    a += '<button type="button" class="cn-b s' + (p.mi_util ? ' on' : '') + '" data-acc="util" aria-pressed="' + !!p.mi_util + '">' + I.util + 'Me sirve' + (p.util ? ' <span class="n">' + p.util + '</span>' : '') + '</button>';
    if ((p.tipo === 'charla' || p.tipo === 'feria') && !past)
      a += '<button type="button" class="cn-b s' + (p.mi_asistire ? ' on' : '') + '" data-acc="asistire" aria-pressed="' + !!p.mi_asistire + '">' + I.ir + (p.mi_asistire ? 'Me apunté' : 'Voy a ir') + (p.asistire ? ' <span class="n">' + p.asistire + '</span>' : '') + '</button>';
    if (p.fecha && !past) a += '<span class="cn-pop"><button type="button" class="cn-b s" data-acc="cal" aria-expanded="false">' + I.cal + 'Al calendario</button></span>';
    if (p.enlace) a += '<a class="cn-b s" href="' + E(p.enlace) + '" target="_blank" rel="noopener noreferrer">' + I.enlace + 'Más información</a>';
    a += '<button type="button" class="cn-b s" data-acc="preguntar" aria-expanded="false">' + I.preg + 'Preguntar</button></div>';
    a += '<div class="cn-preg" data-form hidden></div>';
    if (p.faq && p.faq.length) a += '<details><summary>Dudas resueltas por tu DECE (' + p.faq.length + ')</summary><div class="cn-faq">' +
      p.faq.map(faqHtml).join('') + '</div></details>';
    a += '<p class="cn-pie">' + E(p.autor || 'Orientación') + ' · ' + hace(p.creado) + (p.editado ? ' · editado' : '') + '</p>';
    return a;
  }

  function accionesDeceBotones(p) {
    var a = '';
    a += '<div class="cn-acc">';
    if (p.retirado) a += '<button type="button" class="cn-b s" data-acc="recuperar">Volver a publicar</button>';
    else {
      a += '<button type="button" class="cn-b s" data-acc="editar">' + I.lapiz + 'Editar</button>';
      a += '<label class="cn-b s cn-subir">' + I.clip + 'Adjuntar archivo<input type="file" data-subir="material" accept="' + ADJ_ACEPTA + '" multiple></label>';
      a += '<button type="button" class="cn-b s" data-acc="' + (p.fijada ? 'desfijar' : 'fijar') + '">' + I.pin + (p.fijada ? 'Quitar de arriba' : 'Fijar arriba') + '</button>';
      a += '<span data-conf><button type="button" class="cn-b s peligro" data-acc="retirar">Retirar</button></span>';
    }
    a += '</div><p class="cn-msg" data-msg-adj role="status" aria-live="polite"></p><p class="cn-pie">' + E(p.autor || 'Orientación') + ' · ' + hace(p.creado) + (p.editado ? ' · editado ' + hace(p.editado) : '') + '</p>';
        return a;
  }

  function accionesDece(p, o) {
    var tot = o.total || 0, pct = tot ? Math.min(100, Math.round(p.vistas / tot * 100)) : 0, evento = p.tipo === 'charla' || p.tipo === 'feria';
    if (p.tipo === 'tarea') {
      var dest = p.destinatarios || 0, pctH = dest ? Math.min(100, Math.round(p.hecho / dest * 100)) : 0;
      var t = '<div class="cn-stats" role="group" aria-label="Cómo va esta tarea" style="grid-template-columns:repeat(3,minmax(0,1fr))">' +
        '<div><b>' + p.hecho + '<small style="font-size:.7em;color:var(--cn-ink3)">/' + dest + '</small></b><span>la hicieron</span></div>' +
        '<div><b>' + p.vistas + '</b><span>la vieron</span></div><div><b>' + p.preguntas + '</b><span>' + (p.preguntas === 1 ? 'pregunta' : 'preguntas') + '</span></div></div>' +
        '<div class="cn-barra" aria-hidden="true"><i style="width:' + pctH + '%"></i></div>';
      if (p.hicieron && p.hicieron.length) t += '<details><summary>Quién la hizo (' + p.hicieron.length + ')</summary><ul class="cn-lista">' + p.hicieron.map(function (x) { return '<li><span>' + E(x.nombre || 'Sin nombre') + '</span><span>' + E(x.curso || '') + '</span></li>'; }).join('') + '</ul></details>';
      var ents = p._ent || [];
      if (ents.length) {
        var grupos = {}; ents.forEach(function (x) { var k = x.cliente || x.estudiante || x.id; (grupos[k] = grupos[k] || { n: x.estudiante, c: x.curso, a: [] }).a.push(x); });
        var gk = Object.keys(grupos);
        t += '<details><summary>Entregas con archivo (' + gk.length + ')</summary><ul class="cn-lista cn-ent">' + gk.map(function (k) { var g = grupos[k]; return '<li><span><b>' + E(g.n || 'Sin nombre') + '</b> <small>' + E(g.c || '') + '</small></span><span class="cn-adjs">' + g.a.map(function (x) { return chipAdj(x, false); }).join('') + '</span></li>'; }).join('') + '</ul></details>';
      }
      if (p.faltan && p.faltan.length) t += '<details><summary>Les falta (' + p.faltan.length + ')</summary><ul class="cn-lista">' + p.faltan.map(function (x) { return '<li><span>' + E(x.nombre || 'Sin nombre') + '</span><span>' + E(x.curso || '') + '</span></li>'; }).join('') + '</ul></details>';
      return t + accionesDeceBotones(p);
    }
    var a = '<div class="cn-stats" role="group" aria-label="Cómo va esta publicación" style="grid-template-columns:repeat(' + (evento ? 4 : 3) + ',minmax(0,1fr))">' +
      '<div><b>' + p.vistas + (tot ? '<small style="font-size:.7em;color:var(--cn-ink3)">/' + tot + '</small>' : '') + '</b><span>la vieron</span></div>' +
      '<div><b>' + p.util + '</b><span>les sirve</span></div>' +
      (evento ? '<div><b>' + p.asistire + '</b><span>van a ir</span></div>' : '') +
      '<div><b>' + p.preguntas + '</b><span>' + (p.preguntas === 1 ? 'pregunta' : 'preguntas') + '</span></div></div>' +
      (tot ? '<div class="cn-barra" aria-hidden="true"><i style="width:' + pct + '%"></i></div>' : '');
    if (evento && p.asistentes && p.asistentes.length)
      a += '<details><summary>Quién va a ir (' + p.asistentes.length + ')</summary><ul class="cn-lista">' +
        p.asistentes.map(function (x) { return '<li><span>' + E(x.nombre || 'Sin nombre') + '</span><span>' + E(x.curso || '') + '</span></li>'; }).join('') + '</ul></details>';
    a += accionesDeceBotones(p);
    return a;
  }

  function faqHtml(x) { return '<div class="cn-qa"><p class="q"><span class="cn-qi" aria-hidden="true">?</span>' + E(x.p) + '</p><p class="r">' + E(x.r) + '</p></div>'; }
  function ver(elm, on) { if (!elm) return; elm.hidden = !on; elm.style.display = on ? '' : 'none'; }
  function cerrarPops(root) { root.querySelectorAll('.cn-pop-m').forEach(function (m) { m.remove(); }); root.querySelectorAll('[data-acc=cal]').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); }); }

  /* =================== ESTUDIANTE =================== */
  function estudiante(o) {
    var sb = o.sb, el = o.el, toast = o.toast || function () {}, C = null, DATOS = null, MIAS = [], filtro = 'todo', abierto = false, NUEVOS = {}, YO = null;
    if (!sb || !el) return;
    el.classList.add('cn');

    function badge(n) {
      if (o.badge) { o.badge.textContent = n > 9 ? '9+' : String(n); o.badge.style.display = n ? '' : 'none'; }
      if (o.alCambiar) o.alCambiar();
    }
    function tira() {
      if (!o.tira) return;
      var n = (C && C.nuevas) || 0, r = (C && C.respuestas) || 0, tz = (C && C.tareas) || 0;
      if (!C || (!n && !r && !tz)) { o.tira.innerHTML = ''; ver(o.tira, false); return; }
      var partes = []; if (tz) partes.push(tz === 1 ? '1 tarea por hacer' : tz + ' tareas por hacer'); if (n) partes.push(n === 1 ? '1 publicación nueva' : n + ' publicaciones nuevas'); if (r) partes.push(r === 1 ? '1 respuesta de tu DECE' : r + ' respuestas de tu DECE');
      ver(o.tira, true);
      o.tira.innerHTML = '<button type="button" class="cn-tira cn"><img class="fondo" src="' + foto('portada', 2, 900).url + '" alt="" onerror="this.style.display=\'none\'"><span class="tx"><b>Novedades de ' + E(C.nombre + (C.subtitulo ? ' ' + C.subtitulo : '')) + '</b><span>' + E(partes.join(', ').replace(/, ([^,]*)$/, ' y $1')) + '</span></span><span class="ir">Ver ahora</span></button>';
      o.tira.querySelector('button').onclick = function () { if (o.irA) o.irA(); };
    }

    async function iniciar() {
      var r = await sb.rpc('canal_mi_colegio');
      if (r.error || !r.data) { ver(o.nav, false); ver(o.tira, false); if (o.alCambiar) o.alCambiar(); return false; }
      C = r.data;
      ver(o.nav, true);
      badge((C.nuevas || 0) + (C.respuestas || 0)); tira();
      el.innerHTML = '<div class="cn-vacio"><p>Cargando el canal de tu colegio…</p></div>';
      return true;
    }

    async function cargar() {
      var r = await sb.rpc('canal_listar', { p_membrete: C.id }), m = await sb.rpc('canal_mis_preguntas', { p_membrete: C.id });
      if (r.error) { el.innerHTML = '<div class="cn-vacio"><h3>No se pudo abrir el canal</h3><p>' + E(errTxt(r.error)) + '</p><button type="button" class="cn-b p" data-acc="reintentar">Reintentar</button></div>'; return; }
      DATOS = r.data; MIAS = (m && m.data) || [];
      var ad = await sb.rpc('canal_adjuntos', { p_membrete: C.id }); repartirAdj(DATOS.publicaciones, ad && !ad.error ? ad.data : []);
      if (!YO) { try { var u = await sb.auth.getUser(); YO = u && u.data && u.data.user && u.data.user.id; } catch (e) {} }
      DATOS.publicaciones.forEach(function (p) { if (NUEVOS[p.id]) p.vista = false; else if (!p.vista && abierto) NUEVOS[p.id] = 1; });
      pintar();
    }

    function pintar() {
      var P = (DATOS && DATOS.publicaciones) || [], nom = C.nombre + (C.subtitulo ? ' ' + C.subtitulo : '');
      var cuentas = {}; P.forEach(function (p) { if (!pasado(p)) cuentas[p.tipo] = (cuentas[p.tipo] || 0) + 1; });
      var act = P.filter(function (p) { return !pasado(p) && (filtro === 'todo' || p.tipo === filtro); });
      var pas = P.filter(function (p) { return pasado(p); });
      var fc = foto('portada', 1, 1600), nNuevas = P.filter(function (p) { return !p.vista; }).length;
      var prox = P.filter(function (p) { return p.fecha && !pasado(p) && !(p.tipo === 'tarea' && p.mi_hecho); }).sort(function (a, b) { return new Date(a.fecha) - new Date(b.fecha); })[0];
      var h = '<header class="cn-cab"><img class="fondo" src="' + fc.url + '" alt="" onerror="this.style.display=\'none\'"><span class="credito">Foto: ' + E(fc.autor) + ' / Unsplash</span><div class="cn-cab-in">' +
        (C.escudo ? '<img class="esc" src="' + E(C.escudo) + '" alt="Escudo de ' + E(nom) + '">' : '') +
        '<div class="txt"><h2>Canal de ' + E(nom) + '</h2><p>Tareas, charlas, ferias, becas y plazos que publica tu DECE para ti. Pregunta lo que quieras: solo te lee tu orientador.</p>' +
        '<div class="cn-cab-datos">' + (nNuevas ? '<span><b>' + nNuevas + '</b> ' + (nNuevas === 1 ? 'novedad' : 'novedades') + '</span>' : '<span>Estás al día</span>') +
        (function () { var nt = P.filter(function (p) { return p.tipo === 'tarea' && !p.mi_hecho; }).length; return nt ? '<span class="tareas">' + I.tarea + nt + (nt === 1 ? ' tarea por hacer' : ' tareas por hacer') + '</span>' : ''; })() +
        (prox ? '<span>' + I[prox.tipo] + E(TIPOS[prox.tipo].n) + ': ' + E(relativo(prox).toLowerCase()) + '</span>' : '') +
        '<span>' + P.filter(function (p) { return !pasado(p); }).length + ' en el canal</span></div></div></div></header>';
      var tipos = ORDEN.filter(function (k) { return cuentas[k]; });
      if (tipos.length > 1) h += '<div class="cn-chips" role="group" aria-label="Filtrar publicaciones">' +
        '<button type="button" class="cn-chip" data-filtro="todo" aria-pressed="' + (filtro === 'todo') + '">Todo<i>' + P.filter(function (p) { return !pasado(p); }).length + '</i></button>' +
        tipos.map(function (k) { return '<button type="button" class="cn-chip punto" style="' + vars(k) + '" data-filtro="' + k + '" aria-pressed="' + (filtro === k) + '">' + TIPOS[k].pl + '<i>' + cuentas[k] + '</i></button>'; }).join('') + '</div>';
      if (!P.length) h += '<div class="cn-vacio"><h3>Tu colegio aún no ha publicado nada</h3><p>Cuando tu DECE anuncie una charla, una feria de universidades, una beca o un plazo, aparecerá aquí y te lo marcaremos como nuevo.</p></div>';
      else if (!act.length) h += '<div class="cn-vacio"><h3>Nada pendiente por ahora</h3><p>Todo lo publicado ya pasó. Lo tienes abajo, en «Ya pasaron».</p></div>';
      else {
        var dest = filtro === 'todo' && prox && act.length > 1 ? prox : null;
        if (dest) h += tarjeta(dest, 'est', { dest: true });
        var resto = act.filter(function (p) { return p !== dest; });
        if (resto.length) h += (dest ? '<h3 class="cn-sub">Todo lo publicado</h3>' : '') + '<div class="cn-grid">' + resto.map(function (p) { return tarjeta(p, 'est'); }).join('') + '</div>';
      }
      if (pas.length) h += '<details class="cn-sec"><summary>Ya pasaron (' + pas.length + ')</summary><div class="cn-grid" style="padding:8px 0 4px">' + pas.map(function (p) { return tarjeta(p, 'est'); }).join('') + '</div></details>';
      var faq = (DATOS && DATOS.faq_general) || [];
      if (faq.length) h += '<section class="cn-sec cn-faqsec"><h3>Dudas que ya respondió tu DECE</h3><p>Preguntas de otros estudiantes, sin nombres, que tu orientador decidió compartir.</p><div class="cn-faq">' +
        faq.map(faqHtml).join('') + '</div></section>';
      var fo = foto('orienta', 0, 1400);
      h += '<section class="cn-sec" id="cnMias"><div class="cn-banda"><img class="fondo" src="' + fo.url + '" alt="" onerror="this.style.display=\'none\'"><div class="in"><div><h3>Tus preguntas al DECE</h3><p>Sobre universidades, carreras, becas o lo que necesites. Te respondemos aquí mismo y nadie más ve quién pregunta.</p></div>' +
        '<button type="button" class="cn-b claro" data-acc="preguntar-general" aria-expanded="false">' + I.preg + 'Hacer una pregunta</button></div><span class="credito">Foto: ' + E(fo.autor) + ' / Unsplash</span></div>' +
        '<div class="cn-preg" data-form-general hidden></div>' +
        (MIAS.length ? '<div class="cn-mis">' + MIAS.map(function (q) {
          return '<article class="' + (q.nueva ? 'nueva' : '') + '"><div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap"><span class="cn-estado ' + (q.respuesta ? 'ok' : 'pend') + '">' +
            (q.respuesta ? (q.nueva ? 'Respuesta nueva' : 'Respondida') : 'Esperando respuesta') + '</span><span class="cn-pie">' + hace(q.creado) + '</span></div>' +
            '<p class="q">' + E(q.texto) + '</p>' + (q.sobre ? '<p class="sobre">Sobre: ' + E(q.sobre) + '</p>' : '') +
            (q.respuesta ? '<div class="cn-resp"><b>Tu DECE respondió</b><p>' + E(q.respuesta) + '</p></div>' : '') + '</article>';
        }).join('') + '</div>' : '<p class="cn-pie" style="margin-top:12px">Todavía no has hecho preguntas.</p>') +
        '<p class="cn-nota">' + I.candado + '<span>Tus preguntas solo las lee el DECE de tu colegio. Ningún otro estudiante ve quién pregunta. Por tu seguridad, no escribas teléfonos, correos ni redes sociales.</span></p></section>';
      el.innerHTML = h;
      if (abierto) marcar();
    }

    function formPreg(cont, pubId, titulo) {
      cont.hidden = false;
      cont.innerHTML = '<form class="cn-form" novalidate><label>' + (titulo ? 'Tu pregunta sobre «' + E(titulo) + '»' : 'Tu pregunta') +
        '<textarea maxlength="600" rows="3" required placeholder="Escribe tu duda con calma. Ej.: ¿Hay que llevar algún documento?"></textarea></label><div class="cn-cuenta">0 / 600</div>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><button type="submit" class="cn-b p s">Enviar al DECE</button><button type="button" class="cn-b s" data-acc="cancelar-preg">Cancelar</button><span class="cn-msg" role="status" aria-live="polite"></span></div>' +
        '<p class="nota">Solo la lee tu orientador. No escribas teléfonos, correos ni redes sociales.</p></form>';
      var f = cont.querySelector('form'), ta = f.querySelector('textarea'), msg = f.querySelector('.cn-msg'), cu = f.querySelector('.cn-cuenta');
      ta.focus();
      ta.oninput = function () { cu.textContent = ta.value.length + ' / 600'; msg.textContent = ''; msg.className = 'cn-msg'; };
      f.onsubmit = async function (ev) {
        ev.preventDefault();
        var t = ta.value.trim();
        if (t.length < 5) { msg.className = 'cn-msg err'; msg.textContent = 'Escribe tu pregunta (mínimo 5 letras).'; ta.focus(); return; }
        var b = f.querySelector('[type=submit]'); bloquear(b, true, 'Enviando…');
        var r = await sb.rpc('canal_preguntar', { p_membrete: C.id, p_publicacion: pubId || null, p_texto: t });
        bloquear(b, false);
        if (r.error) { msg.className = 'cn-msg err'; msg.textContent = errTxt(r.error); ta.focus(); return; }
        toast('Pregunta enviada. Te avisaremos aquí cuando te respondan.');
        var m = await sb.rpc('canal_mis_preguntas', { p_membrete: C.id }); MIAS = (m && m.data) || MIAS;
        pintar();
        var s = el.querySelector('#cnMias'); if (s) s.scrollIntoView({ behavior: 'smooth', block: 'start' });
      };
    }

    async function marcar() {
      if (!DATOS || !C) return;
      var ids = DATOS.publicaciones.filter(function (p) { return !p.vista && NUEVOS[p.id] !== 2; }).map(function (p) { NUEVOS[p.id] = 2; return p.id; });
      var hubo = ids.length, resp = C.respuestas;
      if (hubo) { var r = await sb.rpc('canal_marcar_vistas', { p_ids: ids }); if (!r.error) C.nuevas = 0; }
      if (resp) { var r2 = await sb.rpc('canal_respuestas_leidas', { p_membrete: C.id }); if (!r2.error) C.respuestas = 0; }
      if (hubo || resp) { badge(0); tira(); }
    }

    el.addEventListener('click', async function (ev) {
      var b = ev.target.closest('[data-acc],[data-filtro]'); if (!b || !el.contains(b)) { if (!ev.target.closest('.cn-pop')) cerrarPops(el); return; }
      if (b.dataset.filtro) { filtro = b.dataset.filtro; pintar(); return; }
      var acc = b.dataset.acc, card = b.closest('.cn-card'), id = card && card.dataset.id;
      var p = id && DATOS ? DATOS.publicaciones.filter(function (x) { return x.id === id; })[0] : null;
      if (acc !== 'cal') cerrarPops(el);
      if (acc === 'reintentar') { el.innerHTML = '<div class="cn-vacio"><p>Cargando…</p></div>'; cargar(); return; }
      if (acc === 'mas') { var tx = card.querySelector('.cn-texto'); var ab = tx.classList.toggle('corto'); b.textContent = ab ? 'Leer todo' : 'Leer menos'; return; }
      if (acc === 'util' || acc === 'asistire' || acc === 'hecho') {
        if (!p) return; var on = !p['mi_' + acc];
        bloquear(b, true);
        var r = await sb.rpc('canal_reaccionar', { p_id: id, p_tipo: acc, p_on: on });
        if (r.error) { bloquear(b, false); toast(errTxt(r.error), 'error'); return; }
        p['mi_' + acc] = on; p[acc] = r.data.total;
        if (acc === 'hecho') { toast(on ? 'Tarea marcada como hecha. Tu orientador lo verá.' : 'Tarea marcada como pendiente.'); if (C) { C.tareas = Math.max(0, (C.tareas || 0) + (on ? -1 : 1)); tira(); } if (pasado(p) !== !!card.closest('details')) { pintar(); return; } }
        if (acc === 'asistire') toast(on ? 'Apuntado. Tu orientador sabrá que vas a ir.' : 'Ya no estás apuntado.');
        var nueva = document.createElement('div'); nueva.innerHTML = tarjeta(p, 'est'); card.replaceWith(nueva.firstChild);
        var nb = el.querySelector('.cn-card[data-id="' + id + '"] [data-acc=' + acc + ']'); if (nb) nb.focus();
        return;
      }
      if (acc === 'cal') {
        var ab2 = b.parentNode.querySelector('.cn-pop-m'); cerrarPops(el); if (ab2) return;
        var nomC = C.nombre + (C.subtitulo ? ' ' + C.subtitulo : '');
        var mnu = document.createElement('div'); mnu.className = 'cn-pop-m'; mnu.setAttribute('role', 'menu');
        mnu.innerHTML = '<a role="menuitem" href="' + E(urlGoogle(p, nomC)) + '" target="_blank" rel="noopener">Google Calendar</a><button role="menuitem" type="button" data-acc="ics">Otro calendario (iPhone, Outlook)</button>';
        b.parentNode.appendChild(mnu); b.setAttribute('aria-expanded', 'true'); mnu.querySelector('a').focus();
        mnu.querySelector('a').addEventListener('click', function () { setTimeout(function () { cerrarPops(el); }, 50); });
        return;
      }
      if (acc === 'bajar') { bajarAdj(sb, b.dataset.ruta, b.dataset.nom, toast); return; }
      if (acc === 'quitar-adj') {
        bloquear(b, true);
        try { await quitarAdj(sb, b.dataset.adj); toast('Archivo quitado de tu entrega.'); await cargar(); }
        catch (e) { bloquear(b, false); toast(e.message, 'error'); }
        return;
      }
      if (acc === 'ics') { descargarIcs(p, C.nombre); cerrarPops(el); toast('Abre el archivo descargado para guardarlo en tu calendario.'); return; }
      if (acc === 'preguntar') { var fm = card.querySelector('[data-form]'); if (!fm.hidden) { fm.hidden = true; fm.innerHTML = ''; b.setAttribute('aria-expanded', 'false'); return; } b.setAttribute('aria-expanded', 'true'); formPreg(fm, id, p && p.titulo); return; }
      if (acc === 'preguntar-general') { var fg = el.querySelector('[data-form-general]'); if (!fg.hidden) { fg.hidden = true; fg.innerHTML = ''; b.setAttribute('aria-expanded', 'false'); return; } b.setAttribute('aria-expanded', 'true'); formPreg(fg, null, null); return; }
      if (acc === 'cancelar-preg') { var c2 = b.closest('[data-form],[data-form-general]'); c2.hidden = true; c2.innerHTML = ''; var bt = (card || el).querySelector('[aria-expanded=true]'); if (bt) { bt.setAttribute('aria-expanded', 'false'); bt.focus(); } return; }
    });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') cerrarPops(el); });
    el.addEventListener('change', async function (ev) {
      var inp = ev.target.closest('input[data-subir]'); if (!inp || !inp.files || !inp.files.length) return;
      var card = inp.closest('.cn-card'), id = card && card.dataset.id, msg = card && card.querySelector('[data-msg-adj]'), files = [].slice.call(inp.files);
      var mal = files.map(validarArchivo).filter(Boolean);
      if (mal.length) { if (msg) { msg.className = 'cn-msg err'; msg.textContent = mal.join(' '); } inp.value = ''; return; }
      var lab = inp.closest('label'); if (lab) lab.classList.add('ocupado');
      try {
        if (!YO) { var u = await sb.auth.getUser(); YO = u.data.user.id; }
        for (var i = 0; i < files.length; i++) { if (msg) { msg.className = 'cn-msg'; msg.textContent = 'Subiendo ' + (i + 1) + ' de ' + files.length + '…'; } await subirAdj(sb, C.id, id, 'entrega', files[i], YO); }
        var p = DATOS.publicaciones.filter(function (x) { return x.id === id; })[0];
        if (p && !p.mi_hecho && C) { C.tareas = Math.max(0, (C.tareas || 0) - 1); tira(); }
        toast(files.length === 1 ? 'Entrega subida. La tarea queda como hecha y tu orientador ya la ve.' : files.length + ' archivos subidos. La tarea queda como hecha.');
        await cargar();
      } catch (e) { if (msg) { msg.className = 'cn-msg err'; msg.textContent = e.message; } else toast(e.message, 'error'); if (lab) lab.classList.remove('ocupado'); }
      inp.value = '';
    });

    var listo = iniciar();
    return {
      listo: listo,
      abrir: async function () { abierto = true; if (!C) { await listo; if (!C) return; } if (DATOS) pintar(); await cargar(); },
      cerrar: function () { abierto = false; NUEVOS = {}; if (DATOS) DATOS.publicaciones.forEach(function (p) { p.vista = true; }); },
      refrescar: async function () { var r = await sb.rpc('canal_mi_colegio'); if (!r.error && r.data) { C = r.data; badge((C.nuevas || 0) + (C.respuestas || 0)); tira(); } if (DATOS) await cargar(); }
    };
  }

  /* =================== DECE (panel del colegio) =================== */
  function dece(o) {
    var sb = o.sb, el = o.el, col = o.col, toast = o.toast || function () {}, D = null, PQ = [], tab = 'pub', edit = null, filtroQ = 'pend';
    if (!sb || !el || !col) return;
    if (el._cnDece) { el._cnDece.cambiar(o); return el._cnDece; }   // al cambiar de colegio: misma vista, otros datos
    el.classList.add('cn');
    var gen = 0;   // al cambiar de colegio, ignorar respuestas del anterior

    async function cargar() {
      var g = ++gen, r = await sb.rpc('canal_listar', { p_membrete: col.id }), q = await sb.rpc('canal_preguntas_dece', { p_membrete: col.id });
      if (g !== gen) return;
      if (r.error) { el.innerHTML = '<div class="cn-vacio"><h3>No se pudo cargar el canal</h3><p>' + E(errTxt(r.error)) + '</p><button type="button" class="cn-b p" data-acc="reintentar">Reintentar</button></div>'; return; }
      D = r.data; PQ = (q && q.data) || [];
      var ad = await sb.rpc('canal_adjuntos', { p_membrete: col.id }); if (g !== gen) return; repartirAdj(D.publicaciones, ad && !ad.error ? ad.data : []);
      pintar();
    }
    /* Una fila por tarea y estudiante: «Hecha» (con la fecha) o «Le falta». Para llevarlo a Excel o al registro del DECE. */
    function csvTareas() {
      var f = function (d) { if (!d) return ''; var x = new Date(d), z = function (n) { return ('0' + n).slice(-2); }; return z(x.getDate()) + '/' + z(x.getMonth() + 1) + '/' + x.getFullYear(); }, filas = [['Tarea', 'Entrega', 'Curso de la tarea', 'Estudiante', 'Curso', 'Estado', 'Hecha el']];
      (D.publicaciones || []).filter(function (p) { return p.tipo === 'tarea' && !p.retirado; }).forEach(function (p) {
        (p.hicieron || []).forEach(function (x) { filas.push([p.titulo, f(p.fecha), p.curso || 'Todo el colegio', x.nombre || '', x.curso || '', 'Hecha', f(x.cuando)]); });
        (p.faltan || []).forEach(function (x) { filas.push([p.titulo, f(p.fecha), p.curso || 'Todo el colegio', x.nombre || '', x.curso || '', vencido(p) ? 'Vencida sin hacer' : 'Le falta', '']); });
      });
      var csv = '\ufeff' + filas.map(function (r) { return r.map(function (v) { return '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"'; }).join(';'); }).join('\n');
      var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
      a.download = 'tareas-' + (col.codigo || 'colegio') + '.csv'; a.click();
      toast(filas.length > 1 ? 'Descargado: ' + (filas.length - 1) + ' filas.' : 'Aún no hay estudiantes en las tareas.');
    }
    /* PDF de tareas (13/12/2026): se abre en cualquier móvil u ordenador, a diferencia del CSV */
    function cargarLib(u, g) { return window[g] ? Promise.resolve() : new Promise(function (ok, ko) { var s = document.createElement('script'); s.src = u; s.onload = ok; s.onerror = function () { ko(new Error('No se pudo preparar el PDF. Revisa tu conexión.')); }; document.head.appendChild(s); }); }
    async function pdfTareas() {
      await cargarLib('https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js', 'jspdf');
      if (!(window.jspdf && window.jspdf.jsPDF && window.jspdf.jsPDF.API.autoTable)) await cargarLib('https://cdn.jsdelivr.net/npm/jspdf-autotable@3.8.2/dist/jspdf.plugin.autotable.min.js', '__nada');
      var T = (D.publicaciones || []).filter(function (p) { return p.tipo === 'tarea' && !p.retirado; }).sort(function (a, b) { return new Date(a.fecha) - new Date(b.fecha); });
      if (!T.length) { toast('Todavía no hay tareas publicadas.'); return; }
      var doc = new window.jspdf.jsPDF({ unit: 'pt', format: 'a4' }), W = doc.internal.pageSize.getWidth(), nom = (col.nombre || '') + (col.subtitulo ? ' ' + col.subtitulo : '');
      var f = function (d) { if (!d) return ''; var x = new Date(d), z = function (n) { return ('0' + n).slice(-2); }; return z(x.getDate()) + '/' + z(x.getMonth() + 1) + '/' + x.getFullYear(); };
      doc.setFillColor(22, 57, 46); doc.rect(0, 0, W, 78, 'F'); doc.setTextColor(247, 244, 236); doc.setFont('helvetica', 'bold'); doc.setFontSize(17); doc.text('Tareas del canal', 40, 38);
      doc.setFont('helvetica', 'normal'); doc.setFontSize(10); doc.text(doc.splitTextToSize(nom, W - 80)[0] + '  ·  ' + f(new Date()), 40, 58);
      var y = 104;
      T.forEach(function (p) {
        var hic = p.hicieron || [], fal = p.faltan || [], dest = p.destinatarios || (hic.length + fal.length), ent = {}; (p._ent || []).forEach(function (x) { ent[x.cliente] = (ent[x.cliente] || 0) + 1; });
        if (y > 700) { doc.addPage(); y = 50; }
        doc.setTextColor(20, 37, 31); doc.setFont('helvetica', 'bold'); doc.setFontSize(13); doc.text(doc.splitTextToSize(p.titulo, W - 80), 40, y); y += 16 * Math.min(2, doc.splitTextToSize(p.titulo, W - 80).length);
        doc.setFont('helvetica', 'normal'); doc.setFontSize(9.5); doc.setTextColor(90, 95, 90);
        doc.text('Entrega: ' + f(p.fecha) + '   ·   Para: ' + (p.curso || 'todo el colegio') + '   ·   La hicieron ' + hic.length + ' de ' + dest + (vencido(p) ? '   ·   Plazo vencido' : ''), 40, y); y += 8;
        var filas = hic.map(function (x) { return [x.nombre || 'Sin nombre', x.curso || '', 'Hecha', f(x.cuando), ent[x.cliente_id || x.cliente] ? String(ent[x.cliente_id || x.cliente]) : '']; })
          .concat(fal.map(function (x) { return [x.nombre || 'Sin nombre', x.curso || '', vencido(p) ? 'Vencida sin hacer' : 'Le falta', '', '']; }));
        doc.autoTable({ startY: y + 6, head: [['Estudiante', 'Curso', 'Estado', 'Hecha el', 'Archivos']], body: filas.length ? filas : [['Todavía no hay estudiantes en esta tarea', '', '', '', '']], margin: { left: 40, right: 40 },
          styles: { fontSize: 9, cellPadding: 5, textColor: [37, 39, 36] }, headStyles: { fillColor: [15, 107, 92], textColor: 255 }, alternateRowStyles: { fillColor: [244, 247, 245] },
          didParseCell: function (d) { if (d.section === 'body' && d.column.index === 2) d.cell.styles.textColor = /Hecha/.test(d.cell.raw) ? [31, 107, 69] : /Vencida/.test(d.cell.raw) ? [163, 57, 43] : [122, 91, 0]; } });
        y = doc.lastAutoTable.finalY + 28;
      });
      var n = doc.getNumberOfPages(); for (var i = 1; i <= n; i++) { doc.setPage(i); doc.setFontSize(8); doc.setTextColor(140); doc.text('AURZANE OVP · Canal del colegio · página ' + i + ' de ' + n, 40, doc.internal.pageSize.getHeight() - 22); }
      doc.save('tareas-' + (col.codigo || 'colegio') + '-' + new Date().toISOString().slice(0, 10) + '.pdf');
      toast('PDF descargado: ' + T.length + (T.length === 1 ? ' tarea.' : ' tareas.'));
    }
    el.addEventListener('change', async function (ev) {
      var inp = ev.target.closest('input[data-subir=material]'); if (!inp || !inp.files || !inp.files.length) return;
      var card = inp.closest('.cn-card'), id = card && card.dataset.id, msg = card && card.querySelector('[data-msg-adj]'), files = [].slice.call(inp.files);
      var mal = files.map(validarArchivo).filter(Boolean);
      if (mal.length) { if (msg) { msg.className = 'cn-msg err'; msg.textContent = mal.join(' '); } inp.value = ''; return; }
      try {
        for (var i = 0; i < files.length; i++) { if (msg) { msg.className = 'cn-msg'; msg.textContent = 'Subiendo ' + (i + 1) + ' de ' + files.length + '…'; } await subirAdj(sb, col.id, id, 'material', files[i]); }
        toast(files.length === 1 ? 'Archivo adjuntado. Tus estudiantes ya pueden descargarlo.' : files.length + ' archivos adjuntados.');
        await cargar();
      } catch (e) { if (msg) { msg.className = 'cn-msg err'; msg.textContent = e.message; } }
      inp.value = '';
    });
    function pendientes() { return PQ.filter(function (x) { return !x.respuesta && !x.oculta; }).length; }

    function pintar() {
      var np = pendientes(), P = D.publicaciones || [], act = P.filter(function (p) { return !p.retirado && !pasado(p); }), ret = P.filter(function (p) { return p.retirado; }),
        pas = P.filter(function (p) { return !p.retirado && pasado(p); });
      var fh = foto('portada', 0, 1800), nom = (col.nombre || '') + (col.subtitulo ? ' ' + col.subtitulo : '');
      var h = '<header class="cn-hero"><img class="fondo" src="' + fh.url + '" alt="" onerror="this.style.display=\'none\'"><span class="credito">Foto: ' + E(fh.autor) + ' / Unsplash</span>' +
        '<div class="cn-hero-in"><div class="txt"><p class="cn-hero-sup">' + E(nom) + '</p><h2>Canal del colegio</h2><p>Publica tareas, charlas, ferias, becas y plazos. Tus estudiantes los ven al momento en su portal, se apuntan y te preguntan en privado.</p></div>' +
        '<div class="cn-hero-datos"><div><b>' + act.length + '</b><span>' + (act.length === 1 ? 'publicación activa' : 'publicaciones activas') + '</span></div>' +
        '<button type="button" data-tab="preg" class="' + (np ? 'alerta' : '') + '"><b>' + np + '</b><span>' + (np === 1 ? 'pregunta sin responder' : 'preguntas sin responder') + '</span></button>' +
        '<div><b>' + (D.estudiantes || 0) + '</b><span>' + (D.estudiantes === 1 ? 'estudiante lo ve' : 'estudiantes lo ven') + '</span></div></div></div></header><div class="cn-in">';
      if (!edit) h += '<div class="cn-rapido"><p class="cn-sub" style="margin:0 0 10px">¿Qué quieres anunciar?</p><div class="cn-rapido-g">' + ORDEN.map(function (k) {
        var f2 = foto('rapido_' + k, 0, 500);
        return '<button type="button" class="cn-rap" data-nueva="' + k + '" style="' + vars(k) + '"><img src="' + f2.url + '" alt="" loading="lazy" onerror="this.style.display=\'none\'"><span class="et">' + I[k] + E(TIPOS[k].n) + '</span><small>' + E(TIPOS[k].ayuda) + '</small></button>';
      }).join('') + '</div></div>';
      h += '<div class="cn-tabs" role="tablist" aria-label="Canal del colegio">' +
        '<button type="button" role="tab" id="cnTabPub" aria-controls="cnPanPub" aria-selected="' + (tab === 'pub') + '" data-tab="pub">Publicaciones <span class="cn-num" style="background:var(--cn-bg3);color:var(--cn-ink)">' + act.length + '</span></button>' +
        '<button type="button" role="tab" id="cnTabPreg" aria-controls="cnPanPreg" aria-selected="' + (tab === 'preg') + '" data-tab="preg">Preguntas' + (np ? ' <span class="cn-num">' + np + '</span>' : '') + '</button></div>';
      h += '<div id="cnPanPub" role="tabpanel" aria-labelledby="cnTabPub"' + (tab === 'pub' ? '' : ' hidden') + '>';
      if (edit) h += editorHtml();
      if (!act.length && !edit && P.length) h += '<div class="cn-vacio"><h3>Nada próximo publicado</h3><p>Lo anterior está abajo, en «Ya pasaron» o «Retiradas».</p><button type="button" class="cn-b p" data-acc="nueva">' + I.mas + 'Nueva publicación</button></div>';
      else if (!act.length && !edit) h += '<div class="cn-vacio"><h3>Tu canal está vacío</h3><p>Elige arriba qué quieres anunciar: la próxima charla, una feria o un plazo de inscripción. En un minuto lo verán todos tus estudiantes.</p></div>';
      else if (act.length) h += '<div class="cn-grid">' + act.map(function (p) { return tarjeta(p, 'dece', { total: D.estudiantes }); }).join('') + '</div>';
      if (!edit && P.some(function (p) { return p.tipo === 'tarea' && !p.retirado; })) h += '<div class="cn-descargas"><button type="button" class="cn-b p s" data-acc="pdfTareas">' + I.pdf + 'Descargar tareas en PDF: quién la hizo y a quién le falta</button><button type="button" class="cn-b s" data-acc="csvTareas">Para Excel (CSV)</button></div>';
      if (pas.length) h += '<details class="cn-sec"><summary>Ya pasaron (' + pas.length + ')</summary><div class="cn-grid" style="padding:8px 0">' + pas.map(function (p) { return tarjeta(p, 'dece', { total: D.estudiantes }); }).join('') + '</div></details>';
      if (ret.length) h += '<details class="cn-sec"><summary>Retiradas (' + ret.length + '): no las ven tus estudiantes</summary><div class="cn-grid" style="padding:8px 0">' + ret.map(function (p) { return tarjeta(p, 'dece', { total: D.estudiantes }); }).join('') + '</div></details>';
      h += '</div><div id="cnPanPreg" role="tabpanel" aria-labelledby="cnTabPreg"' + (tab === 'preg' ? '' : ' hidden') + '>' + preguntasHtml() + '</div></div>';
      el.innerHTML = h;
      if (edit) iniciarEditor(tab === 'pub' && edit._foco);
      if (edit) edit._foco = false;
      if (o.alPendientes) o.alPendientes(np);
    }

    /* ----- editor con vista previa ----- */
    function fotoLibre(tipo, sin) {   // la foto de ese tipo menos usada en lo que ya está publicado, para no repetir
      var n = (FOTOS[tipo] || FOTOS.aviso).length, uso = [];
      for (var i = 0; i < n; i++) uso.push(0);
      ((D && D.publicaciones) || []).forEach(function (p) { if (p.tipo === tipo && !p.retirado && p.id !== sin) uso[(p.foto || 0) % n]++; });
      var m = 0; for (var j = 1; j < n; j++) if (uso[j] < uso[m]) m = j; return m;
    }
    function vacioEd() { return { id: null, tipo: 'charla', titulo: '', cuerpo: '', fecha: null, lugar: '', enlace: '', foto: 0, curso: '', fijada: false }; }
    function localDT(f) { if (!f) return ''; var d = new Date(f), z = function (n) { return ('0' + n).slice(-2); }; return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate()) + 'T' + z(d.getHours()) + ':' + z(d.getMinutes()); }
    function editorHtml() {
      var cursos = o.cursos || [];
      return '<form class="cn-editor" id="cnEd" novalidate style="' + vars(edit.tipo) + '"><div class="cn-form">' +
        '<h3 style="font-size:1.2rem">' + (edit.id ? 'Editar publicación' : 'Nueva publicación') + '</h3>' +
        '<div><span style="font-size:.84rem;font-weight:600;color:var(--cn-ink2)">¿Qué quieres publicar?</span><div class="cn-tipos" role="group" aria-label="Tipo de publicación" style="margin-top:6px">' +
        ORDEN.map(function (k) { return '<button type="button" data-tipo="' + k + '" aria-pressed="' + (edit.tipo === k) + '" style="' + vars(k) + '">' + I[k] + TIPOS[k].n + '</button>'; }).join('') +
        '</div><p class="cn-pie" id="cnAyuda" style="margin-top:6px">' + E(TIPOS[edit.tipo].ayuda) + '</p></div>' +
        '<label>Título<input id="cnTit" maxlength="120" required value="' + E(edit.titulo) + '" placeholder="Ej.: Charla de la Universidad Central sobre Medicina"></label><div class="cn-cuenta" id="cnTitN"></div>' +
        '<label><span>Texto <small>(qué es, a quién va dirigido y qué tienen que hacer)</small></span><textarea id="cnCue" maxlength="2000" rows="5" placeholder="Ej.: Vienen dos estudiantes de último año a contar cómo es la carrera. Trae tus dudas.">' + E(edit.cuerpo) + '</textarea></label><div class="cn-cuenta" id="cnCueN"></div>' +
        '<div class="fila"><label><span id="cnFechaL">Fecha y hora</span><input type="datetime-local" id="cnFecha" value="' + localDT(edit.fecha) + '"></label>' +
        '<label><span>Lugar <small>(opcional)</small></span><input id="cnLug" maxlength="160" value="' + E(edit.lugar || '') + '" placeholder="Ej.: Salón de actos"></label></div>' +
        '<label><span>Enlace <small>(opcional: inscripción, web de la beca…)</small></span><input id="cnEnl" type="url" inputmode="url" maxlength="500" value="' + E(edit.enlace || '') + '" placeholder="https://…"></label>' +
        '<label>¿Para quién?<select id="cnCur"><option value="">Todo el colegio</option>' + cursos.map(function (c) { return '<option' + (c === edit.curso ? ' selected' : '') + '>' + E(c) + '</option>'; }).join('') +
        (edit.curso && cursos.indexOf(edit.curso) < 0 ? '<option selected>' + E(edit.curso) + '</option>' : '') + '</select></label>' +
        '<div><span style="font-size:.84rem;font-weight:600;color:var(--cn-ink2)">Foto</span><div class="cn-fotos" id="cnFotos" role="group" aria-label="Elegir foto" style="margin-top:6px"></div></div>' +
        '<label><span>Archivos <small>(opcional: la ficha de la tarea, un PDF, fotos… hasta 10 MB cada uno)</small></span><input type="file" id="cnArch" multiple accept="' + ADJ_ACEPTA + '"></label>' +
        '<label class="chk"><input type="checkbox" id="cnFij"' + (edit.fijada ? ' checked' : '') + '>Fijarla arriba del todo</label>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><button type="submit" class="cn-b p">' + (edit.id ? 'Guardar cambios' : 'Publicar') + '</button><button type="button" class="cn-b" data-acc="cancelar-ed">Cancelar</button></div>' +
        '<p class="cn-msg" id="cnEdMsg" role="status" aria-live="polite"></p></div>' +
        '<div class="prev"><p>Vista previa</p><div id="cnPrev"></div></div></form>';
    }
    function leerEd() {
      var f = document.getElementById('cnFecha').value;
      edit.titulo = document.getElementById('cnTit').value; edit.cuerpo = document.getElementById('cnCue').value;
      edit.fecha = f ? new Date(f).toISOString() : null; edit.lugar = document.getElementById('cnLug').value.trim();
      edit.enlace = document.getElementById('cnEnl').value.trim(); edit.curso = document.getElementById('cnCur').value; edit.fijada = document.getElementById('cnFij').checked;
    }
    function previa() {
      leerEd();
      var p = Object.assign({}, edit, { creado: new Date().toISOString(), vista: true });
      document.getElementById('cnPrev').innerHTML = tarjeta(p, 'prev');
      document.getElementById('cnTitN').textContent = edit.titulo.length + ' / 120';
      document.getElementById('cnCueN').textContent = edit.cuerpo.length + ' / 2000';
      var PH = { tarea: ['Ej.: Investigar tres carreras que te interesen', 'Ej.: Busca en AURZANE tres carreras, anota en qué universidades se estudian y qué nota piden. Súbelo aquí en PDF o foto.'],
        charla: ['Ej.: Charla de la Universidad Central sobre Medicina', 'Ej.: Vienen dos estudiantes de último año a contar cómo es la carrera. Trae tus dudas.'],
        feria: ['Ej.: Feria de universidades en el coliseo', 'Ej.: Más de 20 universidades con stands. Lleva tus preguntas y tu cédula.'],
        beca: ['Ej.: Becas Senescyt para tercer nivel', 'Ej.: Requisitos, documentos y cómo postular. Si tienes dudas, pregúntame aquí.'],
        plazo: ['Ej.: Último día para inscribirse en el examen de admisión', 'Ej.: Inscripción en línea. No lo dejes para el último día.'],
        aviso: ['Ej.: Reunión con padres de familia', 'Ej.: Qué es, a quién va dirigido y qué tienen que hacer.'] }[edit.tipo] || [];
      if (PH.length) { document.getElementById('cnTit').placeholder = PH[0]; document.getElementById('cnCue').placeholder = PH[1]; }
      document.getElementById('cnFechaL').textContent = edit.tipo === 'tarea' ? 'Fecha de entrega' : edit.tipo === 'plazo' ? 'Fecha límite' : (edit.tipo === 'charla' || edit.tipo === 'feria') ? 'Fecha y hora' : 'Fecha (opcional)';
      var fs = FOTOS[edit.tipo] || FOTOS.aviso;
      document.getElementById('cnFotos').innerHTML = fs.map(function (x, i) { return '<button type="button" data-foto="' + i + '" aria-pressed="' + ((edit.foto % fs.length) === i) + '" aria-label="Foto ' + (i + 1) + ' de ' + E(x[1]) + '"><img src="' + foto(edit.tipo, i, 200).url + '" alt=""></button>'; }).join('');
    }
    function iniciarEditor(foco) {
      var f = document.getElementById('cnEd');
      previa();
      f.addEventListener('input', function () { previa(); var m = document.getElementById('cnEdMsg'); m.textContent = ''; m.className = 'cn-msg'; });
      f.addEventListener('click', function (ev) {
        var t = ev.target.closest('[data-tipo]');
        if (t) {
          leerEd(); edit.tipo = t.dataset.tipo; if (!edit._fotoMano) edit.foto = fotoLibre(edit.tipo, edit.id);
          f.querySelectorAll('[data-tipo]').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.tipo === edit.tipo); });
          document.getElementById('cnAyuda').textContent = TIPOS[edit.tipo].ayuda; f.setAttribute('style', vars(edit.tipo)); previa(); return;
        }
        var fo = ev.target.closest('[data-foto]'); if (fo) { leerEd(); edit.foto = +fo.dataset.foto; edit._fotoMano = true; previa(); }
      });
      f.addEventListener('submit', async function (ev) {
        ev.preventDefault(); leerEd();
        var msg = document.getElementById('cnEdMsg'), errs = [];
        if (edit.titulo.trim().length < 4) errs.push(['cnTit', 'Escribe un título (mínimo 4 letras).']);
        if (edit.tipo === 'tarea' && !edit.fecha) errs.push(['cnFecha', 'Pon la fecha de entrega de la tarea.']);
        else if ((edit.tipo === 'charla' || edit.tipo === 'feria' || edit.tipo === 'plazo') && !edit.fecha) errs.push(['cnFecha', 'Pon la fecha: tus estudiantes la necesitan para no perdérsela.']);
        if (edit.enlace && !/^(https?:\/\/)?[^\s\/$.?#][^\s]*\.[^\s]+$/i.test(edit.enlace)) errs.push(['cnEnl', 'El enlace no parece una dirección web. Cópialo desde la barra del navegador.']);
        var arch = [].slice.call((document.getElementById('cnArch') || {}).files || []); arch.map(validarArchivo).filter(Boolean).forEach(function (m) { errs.push(['cnArch', m]); });
        if (errs.length) { msg.className = 'cn-msg err'; msg.textContent = errs.map(function (x) { return x[1]; }).join(' '); document.getElementById(errs[0][0]).focus(); return; }
        var b = f.querySelector('[type=submit]'); bloquear(b, true, edit.id ? 'Guardando…' : 'Publicando…');
        var r = await sb.rpc('canal_guardar', { p_membrete: col.id, p_id: edit.id, p_tipo: edit.tipo, p_titulo: edit.titulo.trim(), p_cuerpo: edit.cuerpo.trim(),
          p_fecha: edit.fecha, p_lugar: edit.lugar || null, p_enlace: edit.enlace || null, p_foto: edit.foto || 0, p_curso: edit.curso || null, p_fijada: edit.fijada });
        bloquear(b, false);
        if (r.error) { msg.className = 'cn-msg err'; msg.textContent = errTxt(r.error); return; }
        var fallosArch = [];
        for (var ai = 0; ai < arch.length; ai++) { msg.className = 'cn-msg'; msg.textContent = 'Subiendo archivo ' + (ai + 1) + ' de ' + arch.length + '…'; try { await subirAdj(sb, col.id, r.data, 'material', arch[ai]); } catch (e) { fallosArch.push(e.message); } }
        if (fallosArch.length) toast('Publicado, pero ' + fallosArch.length + (fallosArch.length === 1 ? ' archivo no se subió: ' : ' archivos no se subieron: ') + fallosArch[0] + ' Puedes adjuntarlo desde la tarjeta.', 'error');
        else toast(edit.id ? 'Cambios guardados.' : 'Publicado. Tus estudiantes ya lo ven en su portal.');
        edit = null; tab = 'pub'; await cargar();
        var c = el.querySelector('.cn-card[data-id="' + r.data + '"]'); if (c) { c.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
      });
      if (foco) { document.getElementById('cnTit').focus({ preventScroll: true }); el.querySelector('#cnEd').scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    }

    /* ----- preguntas ----- */
    function preguntasHtml() {
      var L = PQ.filter(function (x) { return filtroQ === 'pend' ? !x.respuesta && !x.oculta : filtroQ === 'resp' ? x.respuesta && !x.oculta : x.oculta; });
      var n = { pend: 0, resp: 0, ocu: 0 }; PQ.forEach(function (x) { n[x.oculta ? 'ocu' : x.respuesta ? 'resp' : 'pend']++; });
      var h = '<div class="cn-barra-sup"><p>Solo tú (y quien tenga acceso al panel de tu colegio) ves estas preguntas y quién las hace. Si una respuesta sirve a todos, márcala para publicarla sin nombre.</p></div>' +
        '<div class="cn-chips" role="group" aria-label="Filtrar preguntas">' +
        [['pend', 'Sin responder'], ['resp', 'Respondidas'], ['ocu', 'Ocultas']].map(function (x) { return '<button type="button" class="cn-chip" data-fq="' + x[0] + '" aria-pressed="' + (filtroQ === x[0]) + '">' + x[1] + '<i>' + n[x[0]] + '</i></button>'; }).join('') + '</div>';
      if (!L.length) return h + '<div class="cn-vacio"><h3>' + (filtroQ === 'pend' ? 'Todo respondido' : 'Nada por aquí') + '</h3><p>' +
        (filtroQ === 'pend' ? 'Cuando un estudiante te pregunte desde su portal, aparecerá aquí.' : 'No hay preguntas en este apartado.') + '</p></div>';
      return h + '<div class="cn-pq">' + L.map(function (q) {
        var pend = !q.respuesta && !q.oculta;
        return '<article class="' + (pend ? 'pend' : '') + '" data-q="' + q.id + '"><div class="quien">' + avatar(q.estudiante) + '<span class="nm"><b>' + E(q.estudiante || 'Estudiante') + '</b>' + (q.curso ? '<small>' + E(q.curso) + '</small>' : '') + '</span><span class="cuando">' + hace(q.creado) + '</span></div>' +
          (q.sobre ? '<p class="cn-pie">Sobre: ' + E(q.sobre) + '</p>' : '<p class="cn-pie">Pregunta general</p>') +
          '<blockquote>' + E(q.texto) + '</blockquote>' +
          (q.respuesta && !q.editando ? '<div class="resp"><b style="color:var(--cn-ink)">Tu respuesta' + (q.publica ? ' (publicada sin nombre)' : '') + '</b><br>' + E(q.respuesta) + '</div>' : '') +
          (q.oculta ? '<div class="cn-acc"><button type="button" class="cn-b s" data-qacc="mostrar">Volver a mostrar</button></div>' :
            (pend || q.editando ? formResp(q) : '<div class="cn-acc"><button type="button" class="cn-b s" data-qacc="editar">' + I.lapiz + 'Cambiar respuesta</button><button type="button" class="cn-b s peligro" data-qacc="ocultar">Ocultar</button></div>')) +
          '</article>';
      }).join('') + '</div>';
    }
    function formResp(q) {
      return '<form class="cn-form" data-resp novalidate><label>Tu respuesta<textarea maxlength="2000" rows="3" required placeholder="Responde con claridad. El estudiante la verá en su portal.">' + E(q.respuesta || '') + '</textarea></label>' +
        '<label class="chk"><input type="checkbox" data-pub' + (q.publica ? ' checked' : '') + '>Publicar pregunta y respuesta para todo el colegio, sin el nombre del estudiante</label>' +
        '<label data-tp' + (q.publica ? '' : ' hidden') + '><span>Pregunta tal como se publicará <small>(puedes quitar cualquier detalle personal)</small></span><textarea maxlength="600" rows="2">' + E(q.texto_publico || q.texto) + '</textarea></label>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><button type="submit" class="cn-b p s">Responder</button>' +
        (q.editando ? '<button type="button" class="cn-b s" data-qacc="cancelar">Cancelar</button>' : '<button type="button" class="cn-b s peligro" data-qacc="ocultar">Ocultar (spam o no procede)</button>') +
        '<span class="cn-msg" role="status" aria-live="polite"></span></div></form>';
    }

    el.addEventListener('change', function (ev) {
      if (ev.target.matches('[data-pub]')) { var tp = ev.target.closest('form').querySelector('[data-tp]'); tp.hidden = !ev.target.checked; }
    });
    el.addEventListener('submit', async function (ev) {
      var f = ev.target; if (!f.matches('[data-resp]')) return; ev.preventDefault();
      var art = f.closest('[data-q]'), id = art.dataset.q, tas = f.querySelectorAll('textarea'), msg = f.querySelector('.cn-msg'), pub = f.querySelector('[data-pub]').checked;
      var r0 = tas[0].value.trim(); if (r0.length < 2) { msg.className = 'cn-msg err'; msg.textContent = 'Escribe la respuesta.'; tas[0].focus(); return; }
      var b = f.querySelector('[type=submit]'); bloquear(b, true, 'Enviando…');
      var r = await sb.rpc('canal_responder', { p_id: id, p_respuesta: r0, p_publica: pub, p_texto_publico: pub ? tas[1].value.trim() : null });
      bloquear(b, false);
      if (r.error) { msg.className = 'cn-msg err'; msg.textContent = errTxt(r.error); return; }
      toast(pub ? 'Respondida y publicada sin nombre para todo el colegio.' : 'Respondida. El estudiante la verá en su portal.');
      await cargar();
    });

    el.addEventListener('click', async function (ev) {
      var t = ev.target.closest('[data-tab]'); if (t) { tab = t.dataset.tab; pintar(); var nt = el.querySelector('[role=tab][data-tab=' + tab + ']'); if (nt) { nt.focus({ preventScroll: true }); if (t.closest('.cn-hero')) nt.scrollIntoView({ behavior: 'smooth', block: 'start' }); } return; }
      var rn = ev.target.closest('[data-nueva]'); if (rn) { edit = vacioEd(); edit.tipo = rn.dataset.nueva; edit.foto = fotoLibre(edit.tipo); edit._foco = true; tab = 'pub'; pintar(); return; }
      var fq = ev.target.closest('[data-fq]'); if (fq) { filtroQ = fq.dataset.fq; pintar(); return; }
      var qa = ev.target.closest('[data-qacc]');
      if (qa) {
        var id = qa.closest('[data-q]').dataset.q, q = PQ.filter(function (x) { return x.id === id; })[0], a = qa.dataset.qacc;
        if (a === 'editar') { q.editando = true; pintar(); var ta = el.querySelector('[data-q="' + id + '"] textarea'); if (ta) ta.focus(); return; }
        if (a === 'cancelar') { q.editando = false; pintar(); return; }
        bloquear(qa, true);
        var r = await sb.rpc('canal_ocultar_pregunta', { p_id: id, p_ocultar: a === 'ocultar' });
        bloquear(qa, false);
        if (r.error) { toast(errTxt(r.error), 'error'); return; }
        toast(a === 'ocultar' ? 'Pregunta oculta. La encuentras en «Ocultas».' : 'Pregunta visible de nuevo.'); await cargar(); return;
      }
      var b = ev.target.closest('[data-acc]'); if (!b || !el.contains(b)) return;
      if (b.dataset.acc === 'csvTareas') { csvTareas(); return; }
      if (b.dataset.acc === 'pdfTareas') { bloquear(b, true, 'Preparando el PDF…'); try { await pdfTareas(); } catch (e) { toast(e.message || 'No se pudo preparar el PDF.', 'error'); } bloquear(b, false); return; }
      if (b.dataset.acc === 'bajar') { bajarAdj(sb, b.dataset.ruta, b.dataset.nom, toast); return; }
      if (b.dataset.acc === 'quitar-adj') { bloquear(b, true); try { await quitarAdj(sb, b.dataset.adj); toast('Archivo quitado.'); await cargar(); } catch (e) { bloquear(b, false); toast(e.message, 'error'); } return; }
      var acc = b.dataset.acc, card = b.closest('.cn-card'), pid = card && card.dataset.id, p = pid && D ? D.publicaciones.filter(function (x) { return x.id === pid; })[0] : null;
      if (acc === 'reintentar') { el.innerHTML = '<div class="cn-vacio"><p>Cargando…</p></div>'; cargar(); return; }
      if (acc === 'mas') { var tx = card.querySelector('.cn-texto'); var ab = tx.classList.toggle('corto'); b.textContent = ab ? 'Leer todo' : 'Leer menos'; return; }
      if (acc === 'nueva') { edit = vacioEd(); edit.foto = fotoLibre(edit.tipo); edit._foco = true; tab = 'pub'; pintar(); return; }
      if (acc === 'editar' && p) { edit = Object.assign(vacioEd(), p); edit._fotoMano = true; edit._foco = true; pintar(); return; }
      if (acc === 'cancelar-ed') { edit = null; pintar(); return; }
      if (acc === 'retirar') {
        var w = b.closest('[data-conf]');
        w.innerHTML = '<span class="cn-confirma">¿Retirarla? Dejarán de verla.<button type="button" class="cn-b s peligro" data-acc="retirar-si">Sí, retirar</button><button type="button" class="cn-b s" data-acc="retirar-no">No</button></span>';
        w.querySelector('[data-acc=retirar-no]').focus(); return;
      }
      if (acc === 'retirar-no') { b.closest('[data-conf]').innerHTML = '<button type="button" class="cn-b s peligro" data-acc="retirar">Retirar</button>'; return; }
      if (acc === 'retirar-si' || acc === 'fijar' || acc === 'desfijar' || acc === 'recuperar') {
        bloquear(b, true);
        var r = await sb.rpc('canal_accion', { p_id: pid, p_accion: acc === 'retirar-si' ? 'retirar' : acc });
        bloquear(b, false);
        if (r.error) { toast(errTxt(r.error), 'error'); return; }
        toast({ 'retirar-si': 'Retirada. Está en «Retiradas» por si quieres recuperarla.', fijar: 'Fijada arriba.', desfijar: 'Ya no está fijada.', recuperar: 'Publicada de nuevo.' }[acc]);
        await cargar(); return;
      }
    });

    el.innerHTML = '<div class="cn-vacio"><p>Cargando el canal…</p></div>';
    cargar();
    el._cnDece = {
      recargar: cargar,
      cambiar: function (n) { col = n.col; o.cursos = n.cursos || []; D = null; PQ = []; edit = null; tab = 'pub'; filtroQ = 'pend'; el.innerHTML = '<div class="cn-vacio"><p>Cargando el canal…</p></div>'; cargar(); }
    };
    return el._cnDece;
  }

  window.AurzaneCanal = { estudiante: estudiante, dece: dece, _tarjeta: tarjeta, _foto: foto };
})();
