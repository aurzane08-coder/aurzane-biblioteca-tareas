"""Datos de prueba para revisar las páginas privadas de OVP (portal del estudiante y panel del colegio) sin cuenta real.
Uso: revisar_diseno.py "https://ovp.aurzane.com/colegio.html?qa=dece" "https://ovp.aurzane.com/portal.html?qa=estudiante" \
       --espejo traer/servidor --rutas ejemplos/rutas_ovp.py
Sustituye aurzane-id.js por un cliente falso: sesión inventada y respuestas fijas de Supabase. No toca nada real."""
import json, datetime
ahora = datetime.datetime.now(datetime.timezone.utc)
def f(d, h=0): return (ahora + datetime.timedelta(days=d, hours=h)).isoformat()
C1 = '11111111-1111-1111-1111-111111111111'
PUB = [
 {'id': 'p1', 'tipo': 'charla', 'titulo': 'Charla de la Universidad Central: Medicina', 'cuerpo': 'Vienen dos estudiantes de último año a contar cómo es la carrera.', 'fecha': f(3, 2), 'lugar': 'Salón de actos', 'enlace': 'https://www.uce.edu.ec', 'foto': 0, 'curso': None, 'fijada': False, 'creado': f(-1), 'editado': None, 'retirado': False, 'autor': 'Lcda. Diana', 'vistas': 18, 'util': 7, 'asistire': 12, 'asistentes': [{'nombre': 'Ana Pérez', 'curso': '3.º BGU'}], 'preguntas': 1, 'mi_util': True, 'mi_asistire': False, 'vista': False, 'faq': [{'p': '¿Hay que llevar algo?', 'r': 'Solo tus dudas.'}]},
 {'id': 'p2', 'tipo': 'plazo', 'titulo': 'Inscripciones al examen de acceso', 'cuerpo': 'Último día para inscribirte.', 'fecha': f(1, 5), 'lugar': None, 'enlace': None, 'foto': 1, 'curso': None, 'fijada': False, 'creado': f(-2), 'editado': None, 'retirado': False, 'autor': 'Lcda. Diana', 'vistas': 25, 'util': 10, 'asistire': 0, 'asistentes': [], 'preguntas': 0, 'mi_util': False, 'mi_asistire': False, 'vista': True, 'faq': []},
 {'id': 'p3', 'tipo': 'beca', 'titulo': 'Becas Senescyt 2027', 'cuerpo': 'Becas completas para estudiar en el país y fuera.', 'fecha': None, 'lugar': None, 'enlace': 'https://www.senescyt.gob.ec', 'foto': 0, 'curso': None, 'fijada': True, 'creado': f(-3), 'editado': None, 'retirado': False, 'autor': 'Lcda. Diana', 'vistas': 30, 'util': 14, 'asistire': 0, 'asistentes': [], 'preguntas': 2, 'mi_util': False, 'mi_asistire': False, 'vista': True, 'faq': []},
]
RPC = {
 'colegio_mis_colegios': [{'id': C1, 'nombre': 'Colegio Militar', 'subtitulo': 'N.º 12', 'institucion': 'COMIL 12', 'codigo': 'comil12', 'escudo_url': None, 'color_acento': '#C9A24B', 'rol': 'orientador', 'enfoque': 'militar', 'activo': True}],
 'colegio_estudiantes': [{'cliente_id': 'c1', 'nombre': 'Ana Pérez', 'curso': '3.º BGU', 'creado': f(-20), 'elegidas': 6, 'completadas': 3, 'ultima': f(-1), 'terminado': None, 'comparte': False},
                         {'cliente_id': 'c2', 'nombre': 'Beto Ruiz', 'curso': '2.º BGU', 'creado': f(-19), 'elegidas': 6, 'completadas': 6, 'ultima': f(-2), 'terminado': f(-2), 'comparte': True}],
 'colegio_intereses': [], 'colegio_activar': 0, 'colegio_pendiente': False,
 'ovp_mi_colegio': [{'nombre': 'Colegio Militar', 'subtitulo': 'N.º 12', 'comparte': False}],
 'canal_mi_colegio': {'id': C1, 'nombre': 'Colegio Militar', 'subtitulo': 'N.º 12', 'escudo': None, 'color': '#C9A24B', 'nuevas': 1, 'respuestas': 1},
 'canal_listar@dece': {'rol': 'dece', 'estudiantes': 2, 'publicaciones': PUB},
 'canal_listar@estudiante': {'rol': 'estudiante', 'publicaciones': PUB, 'faq_general': [{'p': '¿Las becas sirven para universidades privadas?', 'r': 'Sí, si están acreditadas.'}]},
 'canal_mis_preguntas': [{'id': 'q1', 'texto': '¿Hay que llevar dinero para la comida?', 'respuesta': 'No, el colegio lleva refrigerio.', 'respondida': f(-1), 'creado': f(-2), 'nueva': True, 'publica': False, 'sobre': 'Feria'}],
 'canal_preguntas_dece': [{'id': 'q2', 'texto': '¿Las becas sirven para privadas?', 'respuesta': None, 'respondida': None, 'por': None, 'publica': False, 'texto_publico': None, 'creado': f(-1), 'oculta': False, 'estudiante': 'Beto Ruiz', 'curso': '2.º BGU', 'sobre': None}],
 'canal_pendientes': 1,
}
CLIENTE = {'id': 'c1', 'nombre': 'Ana Pérez', 'email': 'ana@x.com', 'user_id': 'u1', 'plan': 'premium', 'metodo_pago': 'gratis', 'pago_confirmado': True, 'edad': 17, 'sexo': 'F',
           'institucion': 'COMIL 12', 'curso': '3.º BGU', 'consentimiento_at': f(-20), 'fecha_nacimiento': '2009-05-01', 'membrete_id': C1,
           'activaciones': [{'cliente_id': 'c1', 'test_key': 'chaside', 'activo': True, 'completado': True, 'completado_at': f(-5), 'activado_at': f(-20)},
                            {'cliente_id': 'c1', 'test_key': 'holland', 'activo': True, 'completado': False, 'activado_at': f(-20)}]}
FAKE = """window.crearClienteAurzaneID = function () {
  var quien = new URLSearchParams(location.search).get('qa') || 'estudiante', RPC = %s, CLI = %s;
  var user = { id: quien === 'dece' ? 'u9' : 'u1', email: quien === 'dece' ? 'dece@colegio.ec' : 'ana@x.com', app_metadata: {}, user_metadata: { nombre: 'Ana' } };
  function B(t) { var uno = false, b = {};
    ['select','eq','neq','in','order','limit','update','insert','upsert','delete','is','gte','lte','match','not','or','filter','range'].forEach(function (m) { b[m] = function () { return b; }; });
    b.maybeSingle = b.single = function () { uno = true; return b; };
    b.then = function (ok, ko) { var d = /clientes/.test(t) ? (uno ? CLI : [CLI]) : (uno ? null : []); return Promise.resolve({ data: d, error: null }).then(ok, ko); };
    return b; }
  return { auth: { getSession: async function () { return { data: { session: { user: user, access_token: 'x' } } }; }, getUser: async function () { return { data: { user: user } }; },
      onAuthStateChange: function () { return { data: { subscription: { unsubscribe: function () {} } } }; }, signOut: async function () { return {}; } },
    from: B, storage: { from: function () { return { upload: async function () { return {}; }, getPublicUrl: function () { return { data: { publicUrl: '' } }; } }; } },
    rpc: async function (fn) { var k = fn + '@' + quien; return { data: k in RPC ? RPC[k] : (fn in RPC ? RPC[fn] : null), error: null }; } };
};"""
async def rutas(page, errores):
    js = FAKE % (json.dumps(RPC, ensure_ascii=False), json.dumps(CLIENTE, ensure_ascii=False))
    async def r(route): await route.fulfill(body=js, content_type='application/javascript')
    await page.route('**/aurzane-id.js*', r)
