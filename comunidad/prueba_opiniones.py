import subprocess, json, uuid
U={'ana':'00000000-0000-0000-0000-0000000000a1','beto':'00000000-0000-0000-0000-0000000000b2','caro':'00000000-0000-0000-0000-0000000000c3','dani':'00000000-0000-0000-0000-0000000000d4','admin':'00000000-0000-0000-0000-0000000000ad'}
def q(sql, quien=None):
    pre = "set role anon;" if quien=='anon' else (f"set role authenticated; set request.jwt.claim.sub='{U[quien]}';" if quien else "")
    r = subprocess.run(['psql','-h','/tmp/pg','-p','5499','-U','postgres','-d','t','-At','-v','ON_ERROR_STOP=1','-c', pre + sql], capture_output=True, text=True)
    out='\n'.join(l for l in r.stdout.strip().split('\n') if l not in ('SET','RESET') and not l.startswith(('INSERT ','UPDATE ','DELETE ')))
    return (out.strip(), r.stderr.strip().split('\n')[0][:140])
ok=fallos=0
def es(nombre, cond, info=''):
    global ok, fallos
    if cond: ok+=1
    else: fallos+=1; print('FALLO:', nombre, info)
BUENO="La universidad tiene buenos profesores y un ambiente muy agradable para estudiar, la recomiendo."
def ins(quien, uni, texto=BUENO, extra=''):
    t=texto.replace("'","''")
    return q(f"insert into opiniones (iso,uni,relacion,general,texto{',' if extra else ''}{extra.split('=')[0] if extra else ''}) values ('es','{uni}','estudiante',4,'{t}'{',' if extra else ''}{extra.split('=')[1] if extra else ''}) returning id, estado", quien)
o,e=q("select count(*) from opiniones_publicas",'anon'); es('anon lee vista', o=='0', e)
o,e=q("select * from opiniones",'anon'); es('anon no lee tabla', 'permission denied' in e, e)
o,e=ins('anon','usal'); es('anon no inserta', 'permission denied' in e, e)
o,e=ins('ana','usal'); es('ana publica', o.endswith('|publicada'), (o,e)); ida=o.split('|')[0]
o,e=ins('ana','usal'); es('una por uni', 'duplicate key' in e, e)
for nombre, texto, esperado in [
  ('insulto', 'Los profesores son unos cabrones y no explican nada, no vayan a esta universidad nunca.', 'lenguaje'),
  ('insulto disfrazado', 'Los profesores son unos c4br0nes y no explican nada, no vayan a esta universidad nunca.', 'lenguaje'),
  ('correo', 'Si quieres saber más escríbeme a juan.perez@gmail.com y te cuento todo de la universidad.', 'datos_personales'),
  ('correo arroba', 'Si quieres saber más escríbeme a juan perez arroba gmail.com y te cuento todo de la uni.', 'datos_personales'),
  ('telefono', 'Para dudas llama al 612 345 678 y te ayudo con la matrícula de la universidad sin problema.', 'datos_personales'),
  ('telefono+', 'Para dudas llama al +34612345678 y te ayudo con la matrícula de la universidad sin problema.', 'datos_personales'),
  ('enlace', 'Mira toda la información en www.mipagina.com porque aquí no cabe todo lo que quiero contar.', 'datos_personales'),
  ('dominio', 'Mira toda la información en mipagina.com porque aquí no cabe todo lo que quiero contar ahora.', 'datos_personales'),
  ('whatsapp', 'Tenemos un grupo de whatsapp de la carrera, pregúntame y te agrego para que estés al tanto.', 'datos_personales'),
  ('arroba usuario', 'Sígueme en @juanito_uni que subo cosas de la universidad todos los días, no te arrepentirás.', 'datos_personales'),
]:
    o,e=ins('beto','u-'+nombre.replace(' ','-').replace('+','mas'),texto); es(nombre, esperado in e, (o,e))
for nombre, texto, estado in [
  ('idiota revisión', 'El coordinador es un idiota pero los profesores en general son buenos y se aprende bastante.', 'revision'),
  ('mayúsculas', 'ESTA UNIVERSIDAD ES LO PEOR QUE ME HA PASADO EN LA VIDA, NO LA RECOMIENDO A NADIE NUNCA.', 'revision'),
  ('repetición', 'Muy buena universidadddddddd, los profesores son excelentes y el campus es precioso de verdad.', 'revision'),
  ('años sin bloquear', 'Estudié allí en 2010 2015 2020 y en todos esos años la calidad fue mejorando bastante, muy bien.', 'publicada'),
  ('punto mayúscula', 'Me gustó mucho.Es una universidad seria y los profesores siempre están disponibles para ayudar.', 'publicada'),
  ('instalaciones no es insta', 'Las instalaciones son modernas y la biblioteca abre hasta tarde, muy cómoda para estudiar.', 'publicada'),
]:
    o,e=q(f"delete from opiniones where user_id='{U['caro']}'"); o,e=ins('caro','v-'+str(uuid.uuid4())[:8],texto); es(nombre, o.endswith('|'+estado), (o,e))
o,e=ins('dani','corta','Muy buena.'); es('texto corto', 'check' in e, e)
o,e=q(f"insert into opiniones (iso,uni,relacion,general,texto,estado) values ('es','x1','estudiante',5,'{BUENO}','publicada')",'dani'); es('no fija estado', 'permission denied' in e, e)
o,e=q(f"insert into opiniones (iso,uni,relacion,general,texto,utiles) values ('es','x2','estudiante',5,'{BUENO}',99)",'dani'); es('no fija utiles', 'permission denied' in e, e)
o,e=q(f"insert into opiniones (iso,uni,relacion,general,texto) values ('es','x3','estudiante',7,'{BUENO}')",'dani'); es('nota fuera de rango', 'check' in e, e)
o,e=q(f"insert into opiniones (iso,uni,relacion,general,texto) values ('ES','x4','estudiante',5,'{BUENO}')",'dani'); es('iso mal', 'check' in e, e)
o,e=q("select mia, utiles from opiniones_publicas where uni='usal'",'beto'); es('beto ve sin ser suya', o=='f|0', (o,e))
o,e=q("select mia from opiniones_publicas where uni='usal'",'ana'); es('ana ve mia', o=='t', (o,e))
o,e=q("select count(*) from opiniones where uni='usal'",'beto'); es('beto no ve fila ajena en tabla', o=='0' or 'permission denied' in e, (o,e))
o,e=q("select user_id from opiniones_publicas",'beto'); es('vista sin user_id', 'does not exist' in e, e)
o,e=q(f"insert into opinion_util (opinion) values ('{ida}')",'beto'); es('útil', e=='' , e)
o,e=q(f"insert into opinion_util (opinion) values ('{ida}')",'beto'); es('útil una vez', 'duplicate' in e, e)
o,e=q(f"insert into opinion_util (opinion) values ('{ida}')",'ana'); es('útil propia no', 'propia' in e, e)
o,e=q("select utiles, marcada_util from opiniones_publicas where uni='usal'",'beto'); es('contador útil', o=='1|t', (o,e))
o,e=q(f"delete from opinion_util where opinion='{ida}'",'beto'); o,e=q("select utiles from opiniones_publicas where uni='usal'",'beto'); es('quitar útil', o=='0', (o,e))
o,e=q(f"insert into opinion_denuncias (opinion,motivo) values ('{ida}','ofensiva')",'ana'); es('denuncia propia no', 'propia' in e, e)
for x in ['beto','caro']: q(f"insert into opinion_denuncias (opinion,motivo) values ('{ida}','falsa')",x)
o,e=q("select count(*) from opiniones_publicas where uni='usal'",'anon'); es('2 denuncias sigue visible', o=='1', (o,e))
o,e=q(f"insert into opinion_denuncias (opinion,motivo) values ('{ida}','falsa')",'caro'); es('denuncia repetida', 'duplicate' in e, e)
q(f"insert into opinion_denuncias (opinion,motivo,detalle) values ('{ida}','spam','  ')",'dani')
o,e=q("select count(*) from opiniones_publicas where uni='usal'",'anon'); es('3 denuncias se oculta', o=='0', (o,e))
o,e=q("select estado from mi_opinion where uni='usal'",'ana'); es('autora ve revisión', o=='revision', (o,e))
o,e=q(f"select * from opinion_denuncias",'beto'); es('denuncias no legibles', o=='' or 'permission denied' in e, (o,e))
o,e=q(f"update opiniones set texto='{BUENO} Edito para que se vuelva a publicar sola.' where id='{ida}' returning estado",'ana'); es('editar no republica', o=='revision', (o,e))
o,e=q(f"update opiniones set estado='publicada' where id='{ida}'",'ana'); es('no cambia estado', 'permission denied' in e, e)
o,e=q("select count(*) from admin_opiniones('revision',100)",'beto'); es('no admin rpc', 'solo_admin' in e, e)
o,e=q("select denuncias from admin_opiniones('revision',100) where uni='usal'",'admin'); es('admin lista', o=='3', (o,e))
o,e=q(f"select admin_moderar_opinion('{ida}','publicada')",'admin'); o,e=q("select count(*) from opiniones_publicas where uni='usal'",'anon'); es('admin publica', o=='1', (o,e))
o,e=q(f"select count(*) from opinion_denuncias where opinion='{ida}'"); es('denuncias limpiadas', o=='0', (o,e))
o,e=q(f"delete from opiniones where id='{ida}'",'beto'); o2,e2=q(f"select count(*) from opiniones where id='{ida}'"); es('beto no borra ajena', o2=='1', (o2,e2))
q(f"insert into opinion_denuncias (opinion,motivo) values ('{ida}','datos_personales')",'beto')
o,e=q("select count(*) from opiniones_publicas where uni='usal'",'anon'); es('datos personales oculta al momento', o=='0', (o,e))
q(f"select admin_moderar_opinion('{ida}','retirada','prueba')",'admin')
o,e=q(f"update opiniones set texto='{BUENO} otra' where id='{ida}'",'ana'); es('retirada no editable', 'retirada' in e, e)
o,e=q(f"delete from opiniones where id='{ida}'",'ana'); o2,e2=q(f"select count(*) from opiniones where id='{ida}'"); es('ana borra la suya', o2=='0', (o2,e2))
for i in range(5): ins('dani', f'lim{i}', BUENO+f' Opinión número {i} distinta de las demás.')
o,e=ins('dani','lim5',BUENO+' La sexta.'); es('límite diario', 'limite' in e, (o,e))
o,e=ins('admin','ad1',BUENO+' admin'); es('admin inserta', '|publicada' in o, (o,e))
o,e=ins('beto','dupl',BUENO+' admin'); es('texto repetido a revisión', o.endswith('|revision'), (o,e))
o,e=q("select n, general from opiniones_resumen where uni='lim0'",'anon'); es('resumen', o=='1|4.00', (o,e))
o,e=q("select count(*) from palabras_bloqueadas",'beto'); es('palabras solo admin', o=='0', (o,e))
o,e=q("select count(*) from palabras_bloqueadas",'admin'); es('admin ve palabras', int(o or 0)>100, (o,e))
o,e=q("insert into palabras_bloqueadas values ('prueba','bloquear')",'beto'); es('beto no añade palabras', 'row-level' in e or 'violates' in e, e)
o,e=q("select moderar_texto('hola')",'beto'); es('moderar_texto privado', 'permission denied' in e, e)
print(f'{ok} correctas, {fallos} fallos')
def qs(sql):
    r = subprocess.run(['psql','-h','/tmp/pg','-p','5499','-U','postgres','-d','t','-At','-c', 'set role service_role;' + sql], capture_output=True, text=True)
    return ('\n'.join(l for l in r.stdout.strip().split('\n') if l!='SET'), r.stderr.strip()[:140])
o,e=qs("select count(*) from sistema_opiniones_sin_ia(50)"); es('ia lista pendientes', int(o or 0)>0, (o,e))
o,e=q("select count(*) from sistema_opiniones_sin_ia(50)",'beto'); es('ia rpc no pública', 'permission denied' in e, e)
idx,_=q("select id from opiniones_publicas where uni='lim1'",'anon')
o,e=qs(f"select sistema_marcar_ia('{idx}', false, 'acoso')"); o,e=q("select count(*) from opiniones_publicas where uni='lim1'",'anon'); es('ia oculta', o=='0', (o,e))
o,e=q(f"select motivo, ia_revisada from opiniones where id='{idx}'"); es('ia motivo', o=='ia: acoso|t', (o,e))
print(f'{ok} correctas, {fallos} fallos (con IA)')
