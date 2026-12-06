# -*- coding: utf-8 -*-
"""Genera el SQL que marca el estado oficial de las universidades de Perú y Argentina.

Fuentes (carpeta tools/univ/fuentes):
  sunedu_licenciadas_*.txt     lista oficial de SUNEDU: nombre|fecha|departamento/provincia|gestión
  peru_sin_licencia_*.txt      universidades del catálogo de Perú que no figuran en esa lista
  argentina_spu_*.json         listado oficial de la SPU: tipo de gestión, cerradas y duplicadas

Uso: python3 estado_oficial.py SALIDA.sql
Para actualizar en el futuro basta con sustituir los ficheros de fuentes y volver a ejecutarlo.
El SQL es repetible: se puede ejecutar varias veces y deja siempre el mismo resultado.
"""
import glob, json, os, re, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(AQUI, 'fuentes')
SALIDA = sys.argv[1] if len(sys.argv) > 1 else 'estado_oficial.sql'

ACENTOS_DE = 'ÁÀÄÂÉÈËÊÍÌÏÎÓÒÖÔÚÙÜÛÑÇáàäâéèëêíìïîóòöôúùüûñç'
ACENTOS_A = 'AAAAEEEEIIIIOOOOUUUUNCaaaaeeeeiiiioooouuuunc'


def clave(s):
    """Misma normalización que la función SQL pg_temp.clave(). Si cambias una, cambia la otra."""
    s = s.translate(str.maketrans(ACENTOS_DE, ACENTOS_A)).lower()
    s = re.sub(r'\(.*?\)', ' ', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    s = re.sub(r'\b(s a c|s r l|s a|sac|srl|asociacion civil)\b', ' ', ' ' + s + ' ')
    s = re.sub(r'\b(de|del|la|las|los|el|y|para)\b', ' ', s)
    return ' '.join(s.split())


SQL_CLAVE = f"""create or replace function pg_temp.clave(t text) returns text language sql immutable as $$
  select btrim(regexp_replace(
    regexp_replace(
      regexp_replace(
        regexp_replace(
          regexp_replace(lower(translate(coalesce(t, ''), '{ACENTOS_DE}', '{ACENTOS_A}')), '\\(.*?\\)', ' ', 'g'),
        '[^a-z0-9]+', ' ', 'g'),
      '(^| )(s a c|s r l|s a|sac|srl|asociacion civil)(?= |$)', ' ', 'g'),
    '(^| )(de|del|la|las|los|el|y|para)(?= |$)', ' ', 'g'),
  ' +', ' ', 'g'))
$$;"""


def q(v):
    return 'null' if v in (None, '') else "'" + str(v).replace("'", "''") + "'"


def ultimo(patron):
    fs = sorted(glob.glob(os.path.join(F, patron)))
    if not fs:
        sys.exit('Falta la fuente ' + patron)
    return fs[-1]


def lineas(p):
    return [l.strip() for l in open(p, encoding='utf-8') if l.strip() and not l.startswith('#')]


# ---------------------------------------------------------------- Perú
f_lic = ultimo('sunedu_licenciadas_*.txt')
f_sin = ultimo('peru_sin_licencia_*.txt')
CORTE = re.search(r'(\d{4}-\d{2}-\d{2})', os.path.basename(f_lic)).group(1)
lic = []
for l in lineas(f_lic):
    nombre, fecha, lugar, gestion = [x.strip() for x in l.split('|')]
    if nombre.lower().startswith('escuela de posgrado'):
        continue  # solo posgrado: no ofrecen carreras de pregrado, quedan fuera del catálogo
    d, m, a = fecha.split('-')
    dep, prov = (lugar.split('/') + [''])[:2]
    lic.append((clave(nombre), nombre, f'{a}-{m}-{d}', prov.strip(), dep.strip(), 'pública' if gestion.lower().startswith('púb') else 'privada'))
ALIAS = {k: v for k, v in json.load(open(ultimo('peru_alias.json'), encoding='utf-8')).items() if not k.startswith('_')}
lic = [(clave(ALIAS[r[1]]) if r[1] in ALIAS else r[0],) + r[1:] for r in lic]
sin = [(clave(n), n) for n in lineas(f_sin)]
assert len({c for c, *_ in lic}) == len(lic), 'claves repetidas en la lista de SUNEDU'
assert not ({c for c, *_ in lic} & {c for c, _ in sin}), 'una universidad no puede estar licenciada y sin licencia'

# ---------------------------------------------------------------- Argentina
ar = json.load(open(ultimo('argentina_spu_*.json'), encoding='utf-8'))
ar_tipo = [(clave(n), n, t) for t, ns in ar['tipo'].items() for n in ns]
ar_cerr = [(clave(n), n) for n in ar['cerrada']]
ar_dup = [(clave(a), a, clave(b), b) for a, b in ar['duplicadas']]

v_lic = ',\n'.join('(' + ','.join(q(x) for x in r) + ')' for r in lic)
v_sin = ',\n'.join(f'({q(c)},{q(n)})' for c, n in sin)
v_tipo = ',\n'.join(f'({q(c)},{q(n)},{q(t)})' for c, n, t in ar_tipo)
v_cerr = ',\n'.join(f'({q(c)},{q(n)})' for c, n in ar_cerr)
v_dup = ',\n'.join(f'({q(c)},{q(a)},{q(cb)},{q(b)})' for c, a, cb, b in ar_dup)

sql = f"""-- Estado oficial de universidades de Perú y Argentina
-- Generado por tools/univ/estado_oficial.py. No editar a mano: cambia las fuentes y vuelve a generarlo.
-- Requiere la migración 20261130120000_universidades_estado_oficial.sql.
-- Repetible: se puede ejecutar varias veces. Si algo no cuadra, se detiene y no cambia nada.
begin;

{SQL_CLAVE}

-- ============================================================ PERÚ (SUNEDU, lista al {CORTE})
create temp table _lic (clave text primary key, nombre text, fecha date, ciudad text, region text, tipo text) on commit drop;
insert into _lic values
{v_lic};

create temp table _sin (clave text primary key, nombre text) on commit drop;
insert into _sin values
{v_sin};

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
   set estado_oficial = 'sin_licencia', estado_fecha = date '{CORTE}', estado_fuente = 'SUNEDU'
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
{v_tipo};

create temp table _ar_cerr (clave text primary key, nombre text) on commit drop;
insert into _ar_cerr values
{v_cerr};

create temp table _ar_dup (clave text primary key, nombre text, clave_buena text, nombre_bueno text) on commit drop;
insert into _ar_dup values
{v_dup};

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
"""
open(SALIDA, 'w', encoding='utf-8').write(sql)
print(f'{SALIDA}: Perú {len(lic)} licenciadas y {len(sin)} sin licencia; Argentina {len(ar_tipo)} tipos, {len(ar_cerr)} cerradas, {len(ar_dup)} duplicados')
