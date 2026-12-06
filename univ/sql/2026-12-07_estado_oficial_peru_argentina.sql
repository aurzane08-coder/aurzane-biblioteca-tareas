-- Estado oficial de cada institución según el organismo regulador de su país
-- licenciada   : tiene licencia vigente (por ejemplo, SUNEDU en Perú)
-- sin_licencia : no tiene licencia vigente y no puede admitir estudiantes nuevos
-- cerrada      : cerró, desistió o dejó de funcionar
-- null         : sin dato (resto de países)
-- Las instituciones sin_licencia o cerrada conservan su ficha con un aviso, pero salen de listados, buscadores y conteos.
alter table public.universidades
  add column if not exists estado_oficial text,
  add column if not exists estado_fecha date,
  add column if not exists estado_fuente text;

alter table public.universidades drop constraint if exists universidades_estado_oficial_chk;
alter table public.universidades add constraint universidades_estado_oficial_chk
  check (estado_oficial is null or estado_oficial in ('licenciada', 'sin_licencia', 'cerrada'));

create index if not exists universidades_estado_oficial_idx on public.universidades (pais, estado_oficial);
-- Estado oficial de universidades de Perú y Argentina
-- Generado por tools/univ/estado_oficial.py. No editar a mano: cambia las fuentes y vuelve a generarlo.
-- Requiere la migración 20261130120000_universidades_estado_oficial.sql.
-- Repetible: se puede ejecutar varias veces. Si algo no cuadra, se detiene y no cambia nada.
begin;

create or replace function pg_temp.clave(t text) returns text language sql immutable as $$
  select btrim(regexp_replace(
    regexp_replace(
      regexp_replace(
        regexp_replace(
          regexp_replace(lower(translate(coalesce(t, ''), 'ÁÀÄÂÉÈËÊÍÌÏÎÓÒÖÔÚÙÜÛÑÇáàäâéèëêíìïîóòöôúùüûñç', 'AAAAEEEEIIIIOOOOUUUUNCaaaaeeeeiiiioooouuuunc')), '\(.*?\)', ' ', 'g'),
        '[^a-z0-9]+', ' ', 'g'),
      '(^| )(s a c|s r l|s a|sac|srl|asociacion civil)(?= |$)', ' ', 'g'),
    '(^| )(de|del|la|las|los|el|y|para)(?= |$)', ' ', 'g'),
  ' +', ' ', 'g'))
$$;

-- ============================================================ PERÚ (SUNEDU, lista al 2026-08-25)
create temp table _lic (clave text primary key, nombre text, fecha date, ciudad text, region text, tipo text) on commit drop;
insert into _lic values
('universidad cientifica peru','Universidad Científica del Perú','2026-08-24','Maynas','Loreto','privada'),
('universidad peruana americas','Universidad Peruana de las Américas S.A.C.','2026-07-31','Lima','Lima','privada'),
('universidad nacional tecnologica frontera san ignacio loyola','Universidad Nacional Tecnológica de Frontera San Ignacio de Loyola','2026-02-11','San Ignacio','Cajamarca','pública'),
('universidad interamericana desarrollo','Universidad Interamericana para el Desarrollo','2026-02-08','Lima','Lima','privada'),
('universidad jose carlos mariategui','Universidad José Carlos Mariátegui de Moquegua','2026-01-16','Moquegua','Mariscal Nieto','privada'),
('universidad nacional musica','Universidad Nacional de Música','2025-11-21','Lima','Lima','pública'),
('universidad nacional daniel alomia robles','Universidad Nacional Daniel Alomía Robles','2025-10-28','Huánuco','Huánuco','pública'),
('universidad catolica angeles chimbote','Universidad Católica Los Ángeles de Chimbote','2025-06-12','Santa','Áncash','privada'),
('universidad politecnica peru','Universidad Politécnica del Perú S.A.','2025-05-06','Lima','Lima','privada'),
('universidad privada trujillo','Universidad Privada de Trujillo','2024-11-11','Trujillo','Laredo','privada'),
('universidad peruana centro','Universidad Peruana del Centro','2024-07-18','Huancayo','Junín','privada'),
('universidad nacional ciro alegria','Universidad Nacional Ciro Alegría','2023-10-06','Sánchez Carrión','La Libertad','pública'),
('universidad nacional pedro ruiz gallo','Universidad Nacional Pedro Ruiz Gallo','2023-06-09','Lambayeque','Lambayeque','pública'),
('universidad nacional san luis gonzaga','Universidad Nacional San Luis Gonzaga','2022-01-15','Ica','Ica','pública'),
('universidad autonoma ica','Universidad Autónoma de Ica','2020-06-13','Chincha','Ica','privada'),
('facultad teologia pontificia civil lima','Facultad de Teología Pontificia y Civil de Lima','2020-03-14','Lima','Lima','privada'),
('universidad nacional federico villarreal','Universidad Nacional Federico Villarreal','2020-03-11','Lima','Lima','pública'),
('universidad tecnologica andes','Universidad Tecnológica de los Andes','2020-02-29','Abancay','Apurímac','privada'),
('universidad peruana andes','Universidad Peruana Los Andes','2020-02-18','Huancayo','Junín','privada'),
('universidad nacional micaela bastidas apurimac','Universidad Nacional Micaela Bastidas de Apurímac','2020-02-05','Abancay','Apurímac','pública'),
('universidad nacional jose faustino sanchez carrion','Universidad Nacional José Faustino Sánchez Carrión','2020-01-28','Huaura','Lima','pública'),
('universidad senor sipan','Universidad Señor de Sipán','2020-01-03','Chiclayo','Lambayeque','privada'),
('universidad nacional callao','Universidad Nacional del Callao','2019-12-24','Prov. Const. del Callao','Callao','pública'),
('universidad nacional educacion enrique guzman valle','Universidad Nacional de Educación Enrique Guzmán y Valle','2019-12-13','Lima','Lima','pública'),
('universidad privada norbert wiener','Universidad Privada Norbert Wiener','2019-12-11','Lima','Lima','privada'),
('universidad nacional tumbes','Universidad Nacional de Tumbes','2019-12-03','Tumbes','Tumbes','pública'),
('universidad privada san juan bautista','Universidad Privada San Juan Bautista','2019-11-08','Lima','Lima','privada'),
('universidad nacional amazonica madre dios','Universidad Nacional Amazónica de Madre de Dios','2019-10-12','Tambopata','Madre de Dios','pública'),
('universidad nacional agraria selva','Universidad Nacional Agraria de la Selva','2019-08-29','Leoncio Prado','Huánuco','pública'),
('universidad nacional daniel alcides carrion','Universidad Nacional Daniel Alcides Carrión','2019-08-22','Pasco','Pasco','pública'),
('universidad nacional hermilio valdizan huanuco','Universidad Nacional Hermilio Valdizán','2019-07-26','Huánuco','Huánuco','pública'),
('universidad nacional huancavelica','Universidad Nacional de Huancavelica','2019-07-03','Huancavelica','Huancavelica','pública'),
('universidad nacional intercultural quillabamba','Universidad Nacional Intercultural de Quillabamba','2019-07-02','La Convención','Cusco','pública'),
('universidad tecnologica peru','Universidad Tecnológica del Perú','2019-06-13','Lima','Lima','privada'),
('universidad privada huancayo franklin roosevelt','Universidad Privada de Huancayo Franklin Roosevelt','2019-06-12','Huancayo','Junín','privada'),
('universidad cesar vallejo','Universidad César Vallejo','2019-06-12','Trujillo','La Libertad','privada'),
('universidad huanuco','Universidad de Huánuco','2019-06-06','Huánuco','Huánuco','privada'),
('universidad nacional piura','Universidad Nacional de Piura','2019-05-06','Piura','Piura','pública'),
('universidad nacional san antonio abad cusco','Universidad Nacional de San Antonio Abad del Cusco','2019-05-04','Cusco','Cusco','pública'),
('universidad nacional san martin','Universidad Nacional de San Martín','2019-05-01','San Martín','San Martín','pública'),
('universidad nacional frontera','Universidad Nacional de Frontera','2019-04-06','Sullana','Piura','pública'),
('universidad nacional santa','Universidad Nacional del Santa','2019-03-12','Santa','Áncash','pública'),
('universidad nacional centro peru','Universidad Nacional del Centro del Perú','2019-03-01','Huancayo','Junín','pública'),
('universidad catolica trujillo benedicto xvi','Universidad Católica de Trujillo Benedicto XVI','2019-02-21','Trujillo','La Libertad','privada'),
('universidad nacional autonoma tayacaja daniel hernandez morillo','Universidad Nacional Autónoma de Tayacaja “Daniel Hernández Morillo”','2019-02-15','Tayacaja','Huancavelica','pública'),
('universidad nacional amazonia peruana','Universidad Nacional de la Amazonía Peruana','2019-02-01','Maynas','Loreto','pública'),
('universidad nacional santiago antunez mayolo','Universidad Nacional Santiago Antúnez de Mayolo','2019-01-01','Huaraz','Áncash','pública'),
('universidad nacional autonoma chota','Universidad Nacional Autónoma de Chota','2018-12-08','Chota','Cajamarca','pública'),
('universidad le cordon bleu','Universidad Le Cordon Bleu S.A.C.','2018-11-16','Lima','Lima','privada'),
('universidad nacional ucayali','Universidad Nacional de Ucayali','2018-11-15','Coronel Portillo','Ucayali','pública'),
('universidad maria auxiliadora','Universidad María Auxiliadora','2018-10-19','Lima','Lima','privada'),
('universidad nacional autonoma altoandina tarma','Universidad Nacional Autónoma Altoandina de Tarma','2018-10-19','Tarma','Junín','pública'),
('universidad nacional intercultural amazonia','Universidad Nacional Intercultural de la Amazonia','2018-09-27','Coronel Portillo','Ucayali','pública'),
('universidad nacional trujillo','Universidad Nacional de Trujillo','2018-09-20','Trujillo','La Libertad','pública'),
('universidad catolica sedes sapientiae','Universidad Católica Sedes Sapientiae','2018-09-13','Lima','Lima','privada'),
('universidad nacional canete','Universidad Nacional de Cañete','2018-09-12','Cañete','Lima','pública'),
('universidad nacional san agustin arequipa','Universidad Nacional de San Agustín','2018-08-27','Arequipa','Arequipa','pública'),
('universidad nacional juliaca','Universidad Nacional de Juliaca','2018-08-26','San Román','Puno','pública'),
('universidad nacional intercultural fabiola salazar leguia bagua','Universidad Nacional Intercultural Fabiola Salazar Leguía de Bagua','2018-08-14','Bagua','Amazonas','pública'),
('universidad continental','Universidad Continental','2018-08-11','Huancayo','Junín','privada'),
('universidad autonoma peru','Universidad Autónoma del Perú','2018-07-30','Lima','Lima','privada'),
('universidad nacional cajamarca','Universidad Nacional de Cajamarca','2018-07-17','Cajamarca','Cajamarca','pública'),
('universidad nacional autonoma alto amazonas','Universidad Nacional Autónoma de Alto Amazonas','2018-06-29','Alto Amazonas','Loreto','pública'),
('universidad nacional tecnologica lima sur','Universidad Nacional Tecnológica De Lima Sur','2018-06-21','Lima','Lima','pública'),
('universidad jaime bausate meza','Universidad Jaime Bausate y Meza','2018-06-17','Lima','Lima','privada'),
('universidad nacional jorge basadre grohmann','Universidad Nacional Jorge Basadre Grohmann','2018-06-13','Tacna','Tacna','pública'),
('universidad peruana union','Universidad Peruana Unión','2018-06-07','Lima','Lima','privada'),
('universidad nacional san cristobal huamanga','Universidad Nacional de San Cristóbal de Huamanga','2018-06-01','Huamanga','Ayacucho','pública'),
('universidad nacional barranca','Universidad Nacional de Barranca','2018-05-24','Barranca','Lima','pública'),
('universidad cientifica sur','Universidad Científica del Sur','2018-05-02','Lima','Lima','privada'),
('universidad esan','Universidad ESAN','2018-04-10','Lima','Lima','privada'),
('universidad nacional mayor san marcos','Universidad Nacional Mayor de San Marcos','2018-04-04','Lima','Lima','pública'),
('universidad privada antenor orrego','Universidad Privada Antenor Orrego','2018-03-29','Trujillo','La Libertad','privada'),
('universidad nacional intercultural selva central juan santos atahualpa','Universidad Nacional Intercultural de la selva central Juan Santos Atahualpa','2018-03-23','Chanchamayo','Junín','pública'),
('universidad catolica santo toribio mogrovejo','Universidad Católica Santo Toribio de Mogrovejo','2018-03-22','Chiclayo','Lambayeque','privada'),
('universidad salle','Universidad La Salle','2018-01-19','Arequipa','Arequipa','privada'),
('universidad nacional jaen','Universidad Nacional de Jaén','2018-01-14','Jaén','Cajamarca','pública'),
('universidad nacional moquegua','Universidad Nacional de Moquegua','2017-12-06','Mariscal Nieto','Moquegua','pública'),
('universidad catolica santa maria','Universidad Católica de Santa María','2017-12-31','Arequipa','Arequipa','privada'),
('universidad nacional altiplano','Universidad Nacional del Altiplano','2017-12-30','Puno','Puno','pública'),
('universidad andina cusco','Universidad Andina del Cusco','2017-12-23','Cusco','Cusco','privada'),
('universidad privada tacna','Universidad Privada de Tacna','2017-11-30','Tacna','Tacna','privada'),
('universidad nacional ingenieria','Universidad Nacional de Ingeniería','2017-11-28','Lima','Lima','pública'),
('universidad ciencias humanidades','Universidad de Ciencias y Humanidades','2017-11-21','Lima','Lima','privada'),
('universidad privada norte','Universidad Privada del Norte','2017-11-11','Trujillo','La Libertad','privada'),
('universidad catolica san pablo','Universidad Católica San Pablo','2017-10-22','Arequipa','Arequipa','privada'),
('universidad marcelino champagnat','Universidad Marcelino Champagnat','2017-10-12','Lima','Lima','privada'),
('universidad san ignacio loyola','Universidad San Ignacio de Loyola','2017-10-08','Lima','Lima','privada'),
('universidad peruana ciencias aplicadas','Universidad Peruana de Ciencias Aplicadas','2017-10-06','Lima','Lima','privada'),
('universidad nacional jose maria arguedas','Universidad Nacional José María Arguedas','2017-10-02','Andahuaylas','Apurímac','pública'),
('universidad nacional toribio rodriguez mendoza amazonas','Universidad Nacional Toribio Rodríguez de Mendoza de Amazonas','2017-09-17','Chachapoyas','Amazonas','pública'),
('universidad san martin porres','Universidad de San Martín de Porres','2017-08-11','Lima','Lima','privada'),
('universidad antonio ruiz montoya','Universidad Antonio Ruiz de Montoya','2017-06-03','Lima','Lima','privada'),
('universidad nacional autonoma huanta','Universidad Nacional Autónoma de Huanta','2017-04-19','Huanta','Ayacucho','pública'),
('universidad nacional agraria molina','Universidad Nacional Agraria la Molina','2017-03-20','Lima','Lima','pública'),
('universidad piura','Universidad de Piura','2017-01-27','Piura','Piura','privada'),
('universidad ricardo palma','Universidad Ricardo Palma','2016-12-31','Lima','Lima','privada'),
('universidad femenina sagrado corazon','Universidad Femenina del Sagrado Corazón','2016-12-15','Lima','Lima','privada'),
('universidad ciencias artes america latina','Universidad de Ciencias y Artes de América Latina','2016-10-12','Lima','Lima','privada'),
('universidad desarrollo andino','Universidad para el Desarrollo Andino','2016-09-28','Angaraes','Huancavelica','privada'),
('universidad peruana cayetano heredia','Universidad Peruana Cayetano Heredia','2016-07-27','Lima','Lima','privada'),
('universidad pacifico','Universidad del Pacífico','2016-07-27','Lima','Lima','privada'),
('universidad lima','Universidad de Lima','2016-07-12','Lima','Lima','privada'),
('pontificia universidad catolica peru','Pontificia Universidad Católica del Perú','2016-07-06','Lima','Lima','privada'),
('universidad ingenieria tecnologia','Universidad de Ingeniería y Tecnología','2016-03-25','Lima','Lima','privada');

create temp table _sin (clave text primary key, nombre text) on commit drop;
insert into _sin values
('grupo educativo universidad privada ica','Grupo Educativo Universidad Privada de Ica S.A.C.'),
('universidad alas peruanas','Universidad Alas Peruanas S.A.'),
('universidad andina nestor caceres velasquez','Universidad Andina Néstor Cáceres Velásquez'),
('universidad autonoma municipal olivos','Universidad Autónoma Municipal de los Olivos'),
('universidad autonoma san francisco','Universidad Autónoma San Francisco S.A.C.'),
('universidad ciencias salud','Universidad Ciencias de la Salud S.A.C.'),
('universidad ayacucho federico froebel','Universidad de Ayacucho Federico Froebel S.A.C.'),
('universidad lambayeque','Universidad de Lambayeque S.A.C.'),
('universidad global cusco','Universidad Global del Cusco S.A.C.'),
('universidad inca garcilaso vega','Universidad Inca Garcilaso de la Vega Asociación Civil'),
('universidad latinoamericana cima','Universidad Latinoamericana Cima S.A.C.'),
('universidad maritima peru','Universidad Marítima del Perú S.A.C.'),
('universidad nacional tecnologica san juan lurigancho','Universidad Nacional Tecnológica de San Juan de Lurigancho'),
('universidad particular chiclayo','Universidad Particular de Chiclayo'),
('universidad peruana austral cusco','Universidad Peruana Austral del Cusco S.A.C.'),
('universidad peruana arte orval','Universidad Peruana de Arte Orval S.A.C.'),
('universidad peruana ciencias e informatica','Universidad Peruana de Ciencias e Informática S.A.C.'),
('universidad peruana integracion global','Universidad Peruana de Integración Global S.A.C.'),
('universidad peruana investigacion negocios','Universidad Peruana de Investigación y Negocios S.A.C.'),
('universidad peruana oriente','Universidad Peruana del Oriente S.A.C.'),
('universidad peruana santo tomas aquino ciencia e integracion','Universidad Peruana Santo Tomás de Aquino de Ciencia e Integración S.A.C.'),
('universidad peruana simon bolivar','Universidad Peruana Simón Bolívar S.A.C.'),
('universidad politecnica amazonica','Universidad Politécnica Amazónica S.A.C.'),
('universidad privada antonio guillermo urrelo','Universidad Privada Antonio Guillermo Urrelo S.A.C.'),
('universidad privada arzobispo loayza','Universidad Privada Arzobispo Loayza S.A.C.'),
('universidad privada autonoma sur','Universidad Privada Autónoma del Sur S.A.C.'),
('universidad privada selva peruana','Universidad Privada de la Selva Peruana S.A.C.'),
('universidad privada pucallpa','Universidad Privada de Pucallpa S.A.C.'),
('universidad privada juan mejia baca','Universidad Privada Juan Mejía Baca S.A.C.'),
('universidad privada juan pablo ii','Universidad Privada Juan Pablo II S.A.C.'),
('universidad privada leonardo da vinci','Universidad Privada Leonardo Da Vinci S.A.C.'),
('universidad privada lider peruana','Universidad Privada Líder Peruana S.A.C.'),
('universidad privada peruano alemana','Universidad Privada Peruano Alemana S.A.C.'),
('universidad privada san carlos','Universidad Privada San Carlos S.A.C.'),
('universidad privada sergio bernales','Universidad Privada Sergio Bernales S.A.'),
('universidad privada sise','Universidad Privada Sise S.A.C.'),
('universidad privada telesup','Universidad Privada Telesup S.A.C.'),
('universidad san andres','Universidad San Andrés S.A.C.'),
('universidad san pedro','Universidad San Pedro'),
('universidad santo domingo guzman','Universidad Santo Domingo de Guzmán S.A.C.'),
('universidad seminario biblico andino','Universidad Seminario Bíblico Andino'),
('universidad seminario evangelico lima','Universidad Seminario Evangélico de Lima');

-- Ninguna universidad del catálogo puede coincidir con dos filas oficiales
do $$ begin
  if exists (select pg_temp.clave(nombre) from public.universidades where pais = 'Perú' group by 1 having count(*) > 1) then
    raise exception 'Hay universidades de Perú con el mismo nombre normalizado: revisar antes de continuar';
  end if;
end $$;

-- 1. Universidades licenciadas que ya están en el catálogo
update public.universidades u
   set estado_oficial = 'licenciada', estado_fecha = l.fecha, estado_fuente = 'SUNEDU',
       tipo = coalesce(nullif(u.tipo, ''), l.tipo), visible = true
  from _lic l
 where u.pais = 'Perú' and pg_temp.clave(u.nombre) = l.clave;

-- 2. Universidades licenciadas que faltan: se añaden (sin carreras todavía)
insert into public.universidades (nombre, tipo_ies, tipo, pais, ciudad, region, fuente, estado_oficial, estado_fecha, estado_fuente)
select l.nombre, 'Universidad', l.tipo, 'Perú', l.ciudad, l.region, 'SUNEDU', 'licenciada', l.fecha, 'SUNEDU'
  from _lic l
 where not exists (select 1 from public.universidades u where u.pais = 'Perú' and pg_temp.clave(u.nombre) = l.clave);

-- 3. Universidades sin licencia vigente: se conservan con aviso, fuera de listados
update public.universidades u
   set estado_oficial = 'sin_licencia', estado_fecha = date '2026-08-25', estado_fuente = 'SUNEDU'
  from _sin s
 where u.pais = 'Perú' and pg_temp.clave(u.nombre) = s.clave;

-- Comprobaciones: si no cuadra, se deshace todo
do $$
declare n_lic int; n_sin int; n_esp_lic int; n_esp_sin int;
begin
  select count(*) into n_esp_lic from _lic;
  select count(*) into n_esp_sin from _sin;
  select count(*) into n_lic from public.universidades where pais = 'Perú' and estado_oficial = 'licenciada';
  select count(*) into n_sin from public.universidades u join _sin s on pg_temp.clave(u.nombre) = s.clave where u.pais = 'Perú' and u.estado_oficial = 'sin_licencia';
  if n_lic <> n_esp_lic then raise exception 'Perú: % licenciadas en el catálogo, se esperaban %', n_lic, n_esp_lic; end if;
  if n_sin <> n_esp_sin then raise exception 'Perú: % sin licencia encontradas, se esperaban %', n_sin, n_esp_sin; end if;
  raise notice 'Perú OK: % licenciadas, % sin licencia', n_lic, n_sin;
end $$;

-- ============================================================ ARGENTINA (SPU, diciembre de 2024)
create temp table _ar_tipo (clave text primary key, nombre text, tipo text) on commit drop;
insert into _ar_tipo values
('instituto universitario aeronautico','Instituto Universitario Aeronáutico','pública'),
('instituto universitario ejercito mayor francisco romero','Instituto Universitario del Ejército "Mayor Francisco Romero"','pública'),
('instituto universitario naval','Instituto Universitario Naval','pública'),
('instituto universitario seguridad maritima','Instituto Universitario de Seguridad Marítima','pública'),
('instituto universitario patagonico artes','Instituto Universitario Patagónico de las Artes','pública'),
('instituto universitario seguridad','Instituto Universitario de Seguridad','pública'),
('universidad ciudad autonoma buenos aires','Universidad de la Ciudad Autónoma de Buenos Aires','pública'),
('escuela universitaria teologia','Escuela Universitaria de Teología','privada'),
('instituto universitario cemic','Instituto Universitario CEMIC','privada'),
('instituto universitario cias','Instituto Universitario CIAS','privada'),
('instituto universitario ciencias biomedicas cordoba','Instituto Universitario de Ciencias Biomédicas de Córdoba','privada'),
('instituto universitario ciencias salud','Instituto Universitario de Ciencias de la Salud','privada'),
('instituto universitario ciencias empresariales','Instituto Universitario de Ciencias Empresariales','privada'),
('instituto universitario salud mental asociacion psicoanalitica buenos aires','Instituto Universitario de Salud Mental de la Asociación Psicoanalítica de Buenos Aires','privada'),
('instituto universitario agua saneamiento','Instituto Universitario del Agua y el Saneamiento','privada'),
('instituto universitario eseade','Instituto Universitario ESEADE','privada'),
('instituto universitario isaac abarbanel','Instituto Universitario Isaac Abarbanel','privada'),
('instituto universitario italiano rosario','Instituto Universitario Italiano de Rosario','privada'),
('instituto universitario desarrollo productivo tecnologico empresarial argentina','Instituto Universitario para el Desarrollo Productivo y Tecnológico Empresarial de la Argentina','privada'),
('instituto universitario river plate','Instituto Universitario River Plate','privada'),
('instituto universitario ymca','Instituto Universitario YMCA','privada'),
('pontificia universidad catolica argentina santa maria buenos aires','Pontificia Universidad Católica Argentina "Santa María de los Buenos Aires"','privada'),
('universidad fraternidad agrupaciones santo tomas aquino','Universidad de la Fraternidad de Agrupaciones Santo Tomás de Aquino','privada'),
('universidad san pablo tucuman','Universidad de San Pablo - Tucumán','privada'),
('universidad sur buenos aires','Universidad del Sur de Buenos Aires','privada'),
('universidad escuela argentina negocios','Universidad Escuela Argentina de Negocios','privada'),
('universidad evangelica','Universidad Evangélica','privada'),
('universidad hospital italiano buenos aires','Universidad Hospital Italiano de Buenos Aires','privada'),
('universidad patagonia argentina','Universidad Patagonia Argentina','privada'),
('facultad latinoamericana ciencias sociales','Facultad Latinoamericana de Ciencias Sociales (FLACSO)','internacional'),
('universidad bologna','Universidad de Bologna','extranjera');

create temp table _ar_cerr (clave text primary key, nombre text) on commit drop;
insert into _ar_cerr values
('universidad hebrea bar ilan','Universidad Hebrea Bar Ilan - (Institucion Cerrada - R.M.083/00)'),
('instituto universitario isedet','Instituto Universitario ISEDET'),
('instituto universitario cooperacion','Instituto Universitario de la Cooperación'),
('instituto universitario idea','Instituto Universitario IDEA');

create temp table _ar_dup (clave text primary key, nombre text, clave_buena text, nombre_bueno text) on commit drop;
insert into _ar_dup values
('universidad fasta','Universidad FASTA','universidad fraternidad agrupaciones santo tomas aquino','Universidad de la Fraternidad de Agrupaciones Santo Tomás de Aquino'),
('universidad san pablo t','Universidad San Pablo-T','universidad san pablo tucuman','Universidad de San Pablo - Tucumán'),
('universidad nacional almirante guillermo brown','Universidad Nacional Almirante Guillermo Brown','universidad nacional guillermo brown','Universidad Nacional Guillermo Brown'),
('universidad nacional jose c paz','Universidad Nacional de José C. Paz','universidad nacional jose clemente paz','Universidad Nacional de José Clemente Paz');

-- 4. Tipo de gestión donde hoy está vacío
update public.universidades u set tipo = t.tipo
  from _ar_tipo t
 where u.pais = 'Argentina' and pg_temp.clave(u.nombre) = t.clave and coalesce(u.tipo, '') = '';

-- 5. Instituciones cerradas o que desistieron: se conservan con aviso, fuera de listados
update public.universidades u set estado_oficial = 'cerrada', estado_fecha = date '2024-12-01', estado_fuente = 'SPU'
  from _ar_cerr c
 where u.pais = 'Argentina' and pg_temp.clave(u.nombre) = c.clave;

-- 6. Duplicados: se oculta la copia vacía solo si existe la buena y la copia no tiene carreras
update public.universidades u set visible = false
  from _ar_dup d
 where u.pais = 'Argentina' and pg_temp.clave(u.nombre) = d.clave
   and exists (select 1 from public.universidades b where b.pais = 'Argentina' and pg_temp.clave(b.nombre) = d.clave_buena)
   and not exists (select 1 from public.carreras c where c.universidad_id = u.id);

do $$
declare n_t int; n_c int; n_d int; e_t int; e_c int; e_d int;
begin
  select count(*) into e_t from _ar_tipo; select count(*) into e_c from _ar_cerr; select count(*) into e_d from _ar_dup;
  select count(*) into n_t from public.universidades u join _ar_tipo t on pg_temp.clave(u.nombre) = t.clave where u.pais = 'Argentina' and u.tipo = t.tipo;
  select count(*) into n_c from public.universidades u join _ar_cerr c on pg_temp.clave(u.nombre) = c.clave where u.pais = 'Argentina' and u.estado_oficial = 'cerrada';
  select count(*) into n_d from public.universidades u join _ar_dup d on pg_temp.clave(u.nombre) = d.clave where u.pais = 'Argentina' and not u.visible;
  if n_t <> e_t then raise exception 'Argentina: tipo completado en %, se esperaban %', n_t, e_t; end if;
  if n_c <> e_c then raise exception 'Argentina: % cerradas encontradas, se esperaban %', n_c, e_c; end if;
  if n_d <> e_d then raise exception 'Argentina: % duplicados ocultados, se esperaban %', n_d, e_d; end if;
  raise notice 'Argentina OK: % con tipo, % cerradas, % duplicados ocultos', n_t, n_c, n_d;
end $$;

commit;

-- Resumen
select pais, coalesce(estado_oficial, '-') as estado, count(*) as instituciones, count(*) filter (where not visible) as ocultas
  from public.universidades where pais in ('Perú', 'Argentina') group by 1, 2 order by 1, 2;
