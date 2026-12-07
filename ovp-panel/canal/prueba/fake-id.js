window.crearClienteAurzaneID = function () {
  var who = (new URLSearchParams(location.search).get('qa')) || localStorage.getItem('qa') || 'ana';
  localStorage.setItem('qa', who);
  var U = { ana: ['00000000-0000-0000-0000-0000000000a1', 'ana@x.com'], beto: ['00000000-0000-0000-0000-0000000000b2', 'beto@x.com'], dece: ['00000000-0000-0000-0000-0000000000e5', 'dece@col.ec'], dani: ['00000000-0000-0000-0000-0000000000d4', 'dani@x.com'] };
  var user = { id: U[who][0], email: U[who][1], app_metadata: {}, user_metadata: { nombre: 'Ana' } };
  var session = { user: user, access_token: 'x' };
  var CLI = { id: who === 'beto' ? 'aaaaaaaa-0000-0000-0000-000000000002' : who === 'dani' ? 'aaaaaaaa-0000-0000-0000-000000000004' : 'aaaaaaaa-0000-0000-0000-000000000001', nombre: who === 'beto' ? 'Beto Ruiz' : 'Ana Pérez', email: user.email, user_id: user.id, plan: 'premium', metodo_pago: 'gratis', plan_solicitado_at: '2026-11-20T10:00:00Z', pago_confirmado: true, edad: 17, sexo: 'F', institucion: 'COMIL 12', curso: '3.º BGU', consentimiento_at: '2026-11-20T10:00:00Z', fecha_nacimiento: '2009-05-01', membrete_id: who === 'dani' ? null : '11111111-1111-1111-1111-111111111111', profesional_id: null, grupo_normativo: null, entrevista_realizada: false,
    activaciones: [{ cliente_id: 'x', test_key: 'chaside', activo: true, completado: true, completado_at: '2026-12-01T10:00:00Z', activado_at: '2026-11-20T10:00:00Z' }, { cliente_id: 'x', test_key: 'holland', activo: true, completado: false, activado_at: '2026-11-20T10:00:00Z' }] };
  function B(t) {
    var single = false, b = {};
    ['select', 'eq', 'neq', 'in', 'order', 'limit', 'update', 'insert', 'upsert', 'delete', 'is', 'gte', 'lte', 'match', 'not', 'or', 'filter', 'range'].forEach(function (m) { b[m] = function () { return b; }; });
    b.maybeSingle = b.single = function () { single = true; return b; };
    b.then = function (res, rej) { var d = t === 'clientes_portal' || t === 'clientes' ? (single ? CLI : [CLI]) : (single ? null : []); return Promise.resolve({ data: d, error: null }).then(res, rej); };
    return b;
  }
  return {
    auth: { getSession: async function () { return { data: { session: session } }; }, getUser: async function () { return { data: { user: user } }; },
      onAuthStateChange: function () { return { data: { subscription: { unsubscribe: function () {} } } }; }, signOut: async function () { return {}; }, resetPasswordForEmail: async function () { return {}; } },
    from: B,
    rpc: async function (fn, args) {
      try { var r = await fetch('/rpc/' + fn, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ who: who, args: args || {} }) }); return await r.json(); }
      catch (e) { return { data: null, error: { message: 'Failed to fetch' } }; }
    },
    storage: { from: function () { return { upload: async function () { return {}; }, getPublicUrl: function () { return { data: { publicUrl: '' } }; } }; } }
  };
};
