"""Pruebas del canal del colegio contra un Postgres local con Supabase simulado (base «canal»).
Preparación: comunidad/prueba_mock_supabase.sql + comunidad/opiniones.sql + mock de colegios + ovp-panel/canal.sql."""
import subprocess, json
U = {'ana': ('00000000-0000-0000-0000-0000000000a1', 'ana@x.com'), 'beto': ('00000000-0000-0000-0000-0000000000b2', 'beto@x.com'),
     'caro': ('00000000-0000-0000-0000-0000000000c3', 'caro@x.com'), 'dani': ('00000000-0000-0000-0000-0000000000d4', 'dani@x.com'),
     'admin': ('00000000-0000-0000-0000-0000000000ad', 'admin@x.com'), 'dece': ('00000000-0000-0000-0000-0000000000e5', 'dece@col.ec'),
     'otro': ('00000000-0000-0000-0000-0000000000f6', 'otro@col2.ec')}
C1, C2 = '11111111-1111-1111-1111-111111111111', '22222222-2222-2222-2222-222222222222'


def q(sql, quien=None):
    pre = "set role anon;" if quien == 'anon' else (f"set role authenticated; set request.jwt.claim.sub='{U[quien][0]}'; set request.jwt.claim.email='{U[quien][1]}';" if quien else "")
    r = subprocess.run(['psql', '-h', '/tmp/pg', '-p', '5499', '-U', 'postgres', '-d', 'canal', '-At', '-v', 'ON_ERROR_STOP=1', '-c', pre + sql], capture_output=True, text=True)
    out = '\n'.join(l for l in r.stdout.strip().split('\n') if l not in ('SET', 'RESET'))
    return out.strip(), r.stderr.strip().split('\n')[0][:160]


ok = fallos = 0
def es(n, c, info=''):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print('FALLO:', n, info)

def J(o): return json.loads(o) if o else None

def guardar(quien, col=C1, tipo='charla', titulo='Charla de la Universidad Central', fecha="now() + interval '5 days'", enlace='null', curso='null', pid='null', cuerpo='Ven al salón de actos.'):
    return q(f"select canal_guardar('{col}', {pid}, '{tipo}', '{titulo}', '{cuerpo}', {fecha}, 'Salón de actos', {enlace}, 1, {curso}, false)", quien)

# --- tablas cerradas
for t in ['canal_publicaciones', 'canal_preguntas', 'canal_reacciones', 'canal_vistas']:
    o, e = q(f"select * from {t}", 'anon'); es('anon no lee ' + t, 'permission denied' in e, e)
    o, e = q(f"select count(*) from {t}", 'ana'); es('ana no lee ' + t + ' directo', o == '0' or 'permission denied' in e, (o, e))
o, e = q(f"select canal_listar('{C1}')", 'anon'); es('anon no ejecuta', 'permission denied' in e, e)

# --- publicar
o, e = guardar('dece'); es('dece publica charla', len(o) == 36, (o, e)); P1 = o
o, e = guardar('ana'); es('estudiante no publica', 'permiso' in e, e)
o, e = guardar('otro'); es('DECE de otro colegio no publica', 'permiso' in e, e)
o, e = guardar('admin'); es('admin publica', len(o) == 36, e); PADM = o
o, e = guardar('dece', tipo='feria', fecha='null'); es('feria sin fecha', 'fecha' in e, e)
o, e = guardar('dece', titulo='ab'); es('título corto', 'título' in e, e)
o, e = guardar('dece', tipo='raro'); es('tipo raro', 'tipo' in e, e)
o, e = guardar('dece', tipo='beca', titulo='Becas Senescyt 2027', fecha='null', enlace="'www.senescyt.gob.ec/becas'"); es('beca con enlace sin https', len(o) == 36, e); P2 = o
o, _ = q(f"select enlace from canal_publicaciones where id='{P2}'"); es('enlace pasa a https', o == 'https://www.senescyt.gob.ec/becas', o)
o, e = guardar('dece', tipo='aviso', titulo='Aviso con enlace raro', fecha='null', enlace="'javascript:alert(1)'"); es('enlace javascript rechazado', 'enlace' in e.lower(), (o, e))
o, e = guardar('dece', tipo='aviso', titulo='Aviso con enlace http', fecha='null', enlace="'http://ejemplo.com/x'"); es('http pasa a https', len(o) == 36, e); PH = o
o, _ = q(f"select enlace from canal_publicaciones where id='{PH}'"); es('http→https', o.startswith('https://'), o)
o, e = guardar('dece', tipo='aviso', titulo='Solo para segundo', fecha='null', curso="'2.º BGU'"); P3 = o; es('aviso para un curso', len(o) == 36, e)
o, e = guardar('dece', pid=f"'{P1}'", titulo='Charla de la Universidad Central (cambiada)'); es('editar', o == P1, e)
o, e = guardar('otro', col=C2, pid=f"'{P1}'", titulo='Robo de publicación'); es('otro colegio no edita', 'encontramos' in e or 'permiso' in e, e)
o, e = guardar('dece', col=C1, pid="'00000000-0000-0000-0000-000000000000'"); es('editar inexistente', 'encontramos' in e, e)

# --- lo que ve cada uno
o, e = q(f"select canal_listar('{C1}')", 'ana'); L = J(o); es('ana lista', L and L['rol'] == 'estudiante', e)
ids = [p['id'] for p in L['publicaciones']]
es('ana no ve aviso de 2.º', P3 not in ids, ids); es('ana ve charla', P1 in ids)
es('ana no ve contadores de vistas ni asistentes', all('asistentes' not in p and 'vistas' not in p for p in L['publicaciones']))
o, e = q(f"select canal_listar('{C1}')", 'beto'); es('beto ve aviso de 2.º', P3 in [p['id'] for p in J(o)['publicaciones']])
o, e = q(f"select canal_listar('{C1}')", 'caro'); es('caro (otro colegio) no ve', 'permiso' in e, e)
o, e = q(f"select canal_listar('{C1}')", 'dani'); es('dani (sin colegio) no ve', 'permiso' in e, e)
o, e = q(f"select canal_listar('{C1}')", 'otro'); es('DECE de otro colegio no ve', 'permiso' in e, e)
o, e = q(f"select canal_listar('{C1}')", 'dece'); D = J(o); es('dece lista', D['rol'] == 'dece' and D['estudiantes'] == 2, o[:200])
o, e = q(f"select canal_listar('{C1}')", 'admin'); es('admin lista como dece', J(o)['rol'] == 'dece', e)

# --- mi colegio y novedades
o, e = q("select canal_mi_colegio()", 'ana'); M = J(o); es('ana mi colegio', M and M['id'] == C1, o)
es('ana tiene novedades', M['nuevas'] == len(ids), (M, len(ids)))
o, e = q("select canal_mi_colegio()", 'dani'); es('dani sin colegio = null', o == '', o)
o, e = q(f"select canal_marcar_vistas(array['{P1}','{P3}']::uuid[])", 'ana'); es('ana marca vista solo la suya', o == '1', o)
o, e = q(f"select canal_marcar_vistas(array['{P1}']::uuid[])", 'ana'); es('vista no se duplica', o == '0', o)
o, e = q(f"select canal_marcar_vistas(array['{P1}']::uuid[])", 'caro'); es('caro no marca vista ajena', o == '0', o)
o, e = q("select canal_mi_colegio()", 'ana'); es('novedades bajan', J(o)['nuevas'] == len(ids) - 1, o)

# --- reacciones
o, e = q(f"select canal_reaccionar('{P1}','asistire',true)", 'ana'); es('ana se apunta', J(o)['total'] == 1, (o, e))
o, e = q(f"select canal_reaccionar('{P1}','asistire',true)", 'ana'); es('apuntarse dos veces no duplica', J(o)['total'] == 1, o)
o, e = q(f"select canal_reaccionar('{P1}','util',true)", 'beto'); es('beto me sirve', J(o)['total'] == 1, e)
o, e = q(f"select canal_reaccionar('{P2}','asistire',true)", 'ana'); es('no apuntarse a una beca', 'charlas' in e, e)
o, e = q(f"select canal_reaccionar('{P3}','util',true)", 'ana'); es('ana no reacciona a aviso de 2.º', 'permiso' in e, e)
o, e = q(f"select canal_reaccionar('{P1}','util',true)", 'caro'); es('caro no reacciona', 'permiso' in e, e)
o, e = q(f"select canal_reaccionar('{P1}','odio',true)", 'ana'); es('reacción rara', 'no válida' in e, e)
o, e = q(f"select canal_listar('{C1}')", 'dece'); p1 = [p for p in J(o)['publicaciones'] if p['id'] == P1][0]
es('dece ve asistentes', p1['asistire'] == 1 and p1['asistentes'][0]['nombre'] == 'Ana Pérez', p1)
es('dece ve vistas', p1['vistas'] == 1, p1)
o, e = q(f"select canal_listar('{C1}')", 'ana'); p1a = [p for p in J(o)['publicaciones'] if p['id'] == P1][0]
es('ana ve su estado', p1a['mi_asistire'] and not p1a['mi_util'] and p1a['util'] == 1 and p1a['vista'], p1a)
o, e = q(f"select canal_reaccionar('{P1}','asistire',false)", 'ana'); es('ana se desapunta', J(o)['total'] == 0, o)

# --- preguntas
o, e = q(f"select canal_preguntar('{C1}','{P1}','¿Hay que llevar algo a la charla?')", 'ana'); es('ana pregunta', len(o) == 36, e); Q1 = o
o, e = q(f"select canal_preguntar('{C1}','{P1}','¿Hay que llevar algo a la charla?')", 'ana'); es('pregunta repetida', 'misma' in e, e)
o, e = q(f"select canal_preguntar('{C1}',null,'Escríbeme a ana.perez@gmail.com porfa')", 'ana'); es('correo bloqueado', 'teléfonos' in e, e)
o, e = q(f"select canal_preguntar('{C1}',null,'Mi whatsapp es el que tienes, avísame')", 'ana'); es('redes bloqueadas', 'teléfonos' in e, e)
o, e = q(f"select canal_preguntar('{C1}',null,'Esta charla es una mierda total')", 'ana'); es('insulto bloqueado', 'palabras' in e, e)
o, e = q(f"select canal_preguntar('{C1}',null,'hola')", 'ana'); es('muy corta', 'mínimo' in e, e)
o, e = q(f"select canal_preguntar('{C1}',null,'¿Cuándo son las inscripciones para la universidad pública?')", 'caro'); es('caro no pregunta en C1', 'Solo los estudiantes' in e, e)
o, e = q(f"select canal_preguntar('{C1}','{P3}','¿Esto es para mi curso también o no?')", 'ana'); es('pregunta en publicación que no ve', 'disponible' in e, e)
o, e = q(f"select canal_preguntar('{C1}',null,'¿Cuándo son las inscripciones para la universidad pública?')", 'beto'); es('beto pregunta general', len(o) == 36, e); Q2 = o
o, e = q(f"select canal_pendientes('{C1}')", 'dece'); es('dece 2 pendientes', o == '2', o)
o, e = q(f"select canal_pendientes('{C1}')", 'ana'); es('ana 0 pendientes', o == '0', o)
o, e = q(f"select canal_preguntas_dece('{C1}')", 'dece'); PQ = J(o); es('dece ve preguntas con nombre', len(PQ) == 2 and {x['estudiante'] for x in PQ} == {'Ana Pérez', 'Beto Ruiz'}, o[:300])
o, e = q(f"select canal_preguntas_dece('{C1}')", 'ana'); es('ana no ve preguntas del DECE', 'permiso' in e, e)
o, e = q(f"select canal_preguntas_dece('{C1}')", 'otro'); es('otro DECE no ve', 'permiso' in e, e)
o, e = q(f"select canal_mis_preguntas('{C1}')", 'beto'); es('beto solo ve la suya', len(J(o)) == 1 and J(o)[0]['id'] == Q2, o)
o, e = q(f"select canal_responder('{Q1}','Solo tu cédula y ganas de aprender.', false, null)", 'dece'); es('dece responde', o == 't', e)
o, e = q(f"select canal_responder('{Q1}','hackeo', false, null)", 'otro'); es('otro DECE no responde', 'permiso' in e, e)
o, e = q(f"select canal_responder('{Q1}','hackeo', false, null)", 'ana'); es('ana no responde', 'permiso' in e, e)
o, e = q("select canal_mi_colegio()", 'ana'); es('ana tiene respuesta nueva', J(o)['respuestas'] == 1, o)
o, e = q(f"select canal_respuestas_leidas('{C1}')", 'ana'); es('ana marca leídas', o == '1', o)
o, e = q("select canal_mi_colegio()", 'ana'); es('respuesta leída', J(o)['respuestas'] == 0, o)
o, e = q(f"select canal_responder('{Q2}','Del 10 al 20 de enero en la web de la SENESCYT.', true, '¿Cuándo abren las inscripciones a la universidad pública?')", 'dece'); es('responder público', o == 't', e)
o, e = q(f"select canal_listar('{C1}')", 'ana'); L = J(o)
es('ana ve FAQ general sin nombre', L['faq_general'] and L['faq_general'][0]['p'].startswith('¿Cuándo abren') and 'Beto' not in o, L['faq_general'])
p1a = [p for p in L['publicaciones'] if p['id'] == P1][0]; es('pregunta privada no sale en faq', p1a['faq'] == [], p1a['faq'])
o, e = q(f"select canal_ocultar_pregunta('{Q2}', true)", 'dece'); es('ocultar', o == 't', e)
o, e = q(f"select canal_listar('{C1}')", 'ana'); es('oculta ya no sale', J(o)['faq_general'] == [], o[-200:])
o, e = q(f"select canal_pendientes('{C1}')", 'dece'); es('0 pendientes', o == '0', o)

# --- retirar y recuperar
o, e = q(f"select canal_accion('{P1}','retirar')", 'ana'); es('ana no retira', 'permiso' in e, e)
o, e = q(f"select canal_accion('{P1}','retirar')", 'otro'); es('otro DECE no retira', 'permiso' in e, e)
o, e = q(f"select canal_accion('{P1}','retirar')", 'dece'); es('dece retira', o == 't', e)
o, e = q(f"select canal_listar('{C1}')", 'ana'); es('retirada no se ve', P1 not in [p['id'] for p in J(o)['publicaciones']])
o, e = q(f"select canal_reaccionar('{P1}','util',true)", 'ana'); es('no reaccionar a retirada', 'disponible' in e, e)
o, e = q(f"select canal_listar('{C1}')", 'dece'); es('dece ve retirada al final', J(o)['publicaciones'][-1]['id'] == P1 and J(o)['publicaciones'][-1]['retirado'], [p['id'] for p in J(o)['publicaciones']])
o, e = q(f"select canal_accion('{P1}','recuperar')", 'dece'); es('recuperar', o == 't', e)
o, e = q(f"select canal_accion('{P2}','fijar')", 'dece'); es('fijar', o == 't', e)
o, e = q(f"select canal_listar('{C1}')", 'ana'); es('fijada primero', J(o)['publicaciones'][0]['id'] == P2, o[:200])
o, e = q(f"select canal_accion('{P2}','borrar')", 'dece'); es('acción rara', 'no válida' in e, e)
o, _ = q(f"select count(*) from canal_publicaciones"); es('nada se borra', int(o) >= 5, o)

# --- estudiante retirado del colegio deja de ver
q(f"insert into colegio_bloqueos values ('{C1}','{U['beto'][0]}')")
o, e = q(f"select canal_listar('{C1}')", 'beto'); es('beto bloqueado no ve', 'permiso' in e, e)
o, e = q("select canal_mi_colegio()", 'beto'); es('beto bloqueado sin colegio', o == '', o)
q(f"delete from colegio_bloqueos where user_id='{U['beto'][0]}'")

# --- DECE sin activar (user_id distinto) no publica
q(f"update colegio_miembros set user_id=null where email='dece@col.ec'")
o, e = guardar('dece'); es('DECE sin activar no publica', 'permiso' in e, e)
q(f"update colegio_miembros set user_id='{U['dece'][0]}' where email='dece@col.ec'")

# --- límite de preguntas
for i in range(12):
    o, e = q(f"select canal_preguntar('{C1}',null,'Pregunta número {i} sobre las universidades del país')", 'beto')
es('límite 10 al día', 'Has hecho 10' in e, e)

# --- tareas (08/12/2026)
q("delete from colegio_bloqueos")
o, e = guardar('dece', tipo='tarea', titulo='Trae tu ficha de intereses', fecha='null'); es('tarea sin fecha', 'entrega' in e, e)
o, e = guardar('dece', tipo='tarea', titulo='Trae tu ficha de intereses', fecha="now() + interval '2 days'"); es('tarea creada', len(o) == 36, e); T1 = o
o, e = guardar('dece', tipo='tarea', titulo='Tarea solo para segundo', fecha="now() + interval '2 days'", curso="'2.º BGU'"); T2 = o
o, e = q(f"select canal_mi_colegio()", 'ana'); es('ana tiene 1 tarea pendiente', J(o)['tareas'] == 1, o)
o, e = q(f"select canal_reaccionar('{T1}','hecho',true)", 'ana'); es('ana marca hecha', J(o)['total'] == 1, (o, e))
o, e = q(f"select canal_reaccionar('{P2}','hecho',true)", 'ana'); es('hecho solo en tareas', 'tareas' in e, e)
o, e = q(f"select canal_reaccionar('{T2}','hecho',true)", 'ana'); es('ana no marca tarea de 2.º', 'permiso' in e, e)
o, e = q(f"select canal_reaccionar('{T1}','hecho',true)", 'caro'); es('caro no marca', 'permiso' in e, e)
o, e = q(f"select canal_mi_colegio()", 'ana'); es('ana 0 tareas pendientes', J(o)['tareas'] == 0, o)
o, e = q(f"select canal_listar('{C1}')", 'ana'); t = [x for x in J(o)['publicaciones'] if x['id'] == T1][0]; es('ana ve mi_hecho', t['mi_hecho'] and 'faltan' not in t and 'hicieron' not in t, t)
o, e = q(f"select canal_listar('{C1}')", 'dece'); t = [x for x in J(o)['publicaciones'] if x['id'] == T1][0]
es('dece ve hechas y faltan', t['hecho'] == 1 and t['destinatarios'] == 2 and t['hicieron'][0]['nombre'] == 'Ana Pérez' and t['faltan'][0]['nombre'] == 'Beto Ruiz', t)
t2 = [x for x in J(o)['publicaciones'] if x['id'] == T2][0]; es('tarea de un curso: solo ese curso', t2['destinatarios'] == 1 and t2['faltan'][0]['nombre'] == 'Beto Ruiz', t2)
o, e = q(f"select canal_reaccionar('{T1}','hecho',false)", 'ana'); es('desmarcar', J(o)['total'] == 0, o)

print(f'{ok} bien, {fallos} fallos')
