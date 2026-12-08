P="psql -h /tmp/pg -p 5499 -U postgres -d canal -q -v ON_ERROR_STOP=1"
$P -c "truncate canal_vistas, canal_reacciones, canal_preguntas, canal_publicaciones cascade; delete from colegio_bloqueos; update colegio_miembros set user_id='00000000-0000-0000-0000-0000000000e5' where email='dece@col.ec'"
D="set role authenticated; set request.jwt.claim.sub='00000000-0000-0000-0000-0000000000e5'; set request.jwt.claim.email='dece@col.ec';"
C="'11111111-1111-1111-1111-111111111111'"
$P -c "$D
select canal_guardar($C, null, 'tarea', 'Trae tu ficha de intereses completada', 'Completa la ficha que repartimos en clase y entrégala en el DECE. Si la perdiste, descárgala del enlace.', date_trunc('day', now()) + interval '2 days 13 hours', 'Oficina del DECE', null, 0, null, false);
select canal_guardar($C, null, 'tarea', 'Haz el test CHASIDE en tu portal', 'Entra en Evaluaciones y haz el test CHASIDE antes de la charla.', now() - interval '1 day', null, null, 1, null, false);
select canal_guardar($C, null, 'charla', 'Charla de la Universidad Central: Medicina y Enfermería', 'Vienen dos estudiantes de último año a contar cómo es la carrera, cuántas horas de prácticas hay y qué nota se pide. Trae tus dudas apuntadas.', date_trunc('day', now()) + interval '3 days 10 hours', 'Salón de actos', 'https://www.uce.edu.ec', 0, null, false);
select canal_guardar($C, null, 'feria', 'Feria de universidades en Quito', 'Más de 30 universidades públicas y privadas con stands. Salimos en bus a las 8:00 desde la puerta principal. Necesitas la autorización firmada.', date_trunc('day', now()) + interval '12 days 8 hours', 'Centro de Exposiciones Quito', null, 0, null, false);
select canal_guardar($C, null, 'beca', 'Becas Senescyt 2027 para bachilleres', 'Becas completas para estudiar en universidades del país y del extranjero. Requisito: nota mínima de 8,5 en el examen de acceso. Revisa la convocatoria con tu familia.', null, null, 'senescyt.gob.ec/becas', 0, null, true);
select canal_guardar($C, null, 'plazo', 'Inscripciones al examen de acceso', 'Último día para inscribirte en la plataforma. Te ayudamos en el DECE de 13:00 a 15:00 si tienes problemas con tu cuenta.', date_trunc('day', now()) + interval '1 day 23 hours', null, null, 1, '3.º BGU', false);
select canal_guardar($C, null, 'aviso', 'Entrega de autorizaciones para la feria', 'Recuerda traer la autorización firmada por tu representante antes del viernes.', null, 'Oficina del DECE', null, 0, null, false);
select canal_guardar($C, null, 'charla', 'Charla sobre ingeniería y tecnología', 'Exalumno de la promoción 2019 cuenta su experiencia.', now() - interval '6 days', 'Aula 12', null, 2, null, false);
" >/dev/null
A="set role authenticated; set request.jwt.claim.sub='00000000-0000-0000-0000-0000000000b2'; set request.jwt.claim.email='beto@x.com';"
$P -c "$A select canal_preguntar($C, null, '¿Las becas también sirven para universidades privadas o solo para públicas?');" >/dev/null
F=$($P -At -c "select id from canal_publicaciones where tipo='feria' limit 1")
$P -c "$A select canal_reaccionar('$F', 'asistire', true);" >/dev/null
echo seeded
