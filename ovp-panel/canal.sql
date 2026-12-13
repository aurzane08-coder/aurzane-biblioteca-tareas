-- Canal del colegio (07/12/2026; tareas 08/12/2026). Re-ejecutable.
-- Tareas: el DECE pide algo con fecha de entrega, el estudiante la marca como hecha y el DECE ve quién la hizo y quién falta.
-- El DECE (orientación o dirección del colegio, con acceso activado) publica avisos, charlas, ferias, becas y plazos
-- para SUS estudiantes. Cada estudiante del colegio los ve en su portal OVP («Mi colegio»), puede marcar «Me sirve» o
-- «Voy a ir» y preguntar en privado al DECE. Nadie habla con desconocidos: un estudiante nunca ve a otro estudiante,
-- solo lo que publica su colegio y las preguntas que el DECE decide publicar sin nombre.
-- Todo pasa por funciones (RPC) que comprueban quién es cada uno; las tablas no se leen directamente desde la web.
-- Nada se borra: retirar una publicación o una pregunta solo la oculta (se puede recuperar).
-- Depende de: colegios.sql … colegios8.sql (es_miembro_colegio, colegio_bloqueos) y comunidad/opiniones.sql (moderar_texto).

-- ---------- 1. Tablas ----------
create table if not exists public.canal_publicaciones (
  id uuid primary key default gen_random_uuid(),
  membrete_id uuid not null references public.membretes(id) on delete cascade,
  autor_user uuid default auth.uid(),
  autor_nombre text,
  tipo text not null check (tipo in ('aviso', 'charla', 'feria', 'beca', 'plazo', 'tarea')),
  titulo text not null check (char_length(titulo) between 4 and 120),
  cuerpo text not null default '' check (char_length(cuerpo) <= 2000),
  fecha timestamptz,
  lugar text check (char_length(lugar) <= 160),
  enlace text check (enlace is null or (enlace ~* '^https://[^\s/$.?#][^\s]*$' and char_length(enlace) <= 500)),
  foto smallint not null default 0 check (foto between 0 and 9),
  curso text check (char_length(curso) <= 60),
  fijada boolean not null default false,
  creado timestamptz not null default now(),
  editado timestamptz,
  retirado_at timestamptz
);
create index if not exists canal_pub_membrete on public.canal_publicaciones (membrete_id, creado desc);

create table if not exists public.canal_reacciones (
  publicacion_id uuid not null references public.canal_publicaciones(id) on delete cascade,
  user_id uuid not null,
  cliente_id uuid,
  tipo text not null check (tipo in ('util', 'asistire', 'hecho')),
  creado timestamptz not null default now(),
  primary key (publicacion_id, user_id, tipo)
);

create table if not exists public.canal_vistas (
  publicacion_id uuid not null references public.canal_publicaciones(id) on delete cascade,
  user_id uuid not null,
  creado timestamptz not null default now(),
  primary key (publicacion_id, user_id)
);

create table if not exists public.canal_preguntas (
  id uuid primary key default gen_random_uuid(),
  membrete_id uuid not null references public.membretes(id) on delete cascade,
  publicacion_id uuid references public.canal_publicaciones(id) on delete set null,
  user_id uuid not null,
  cliente_id uuid,
  texto text not null check (char_length(texto) between 5 and 600),
  respuesta text check (char_length(respuesta) <= 2000),
  respondida_at timestamptz,
  respondida_por text,
  publica boolean not null default false,
  texto_publico text check (char_length(texto_publico) <= 600),
  leida boolean not null default true,      -- false: hay respuesta nueva que el estudiante aún no vio
  oculta_at timestamptz,
  creado timestamptz not null default now()
);
create index if not exists canal_preg_membrete on public.canal_preguntas (membrete_id, creado desc);
create index if not exists canal_preg_user on public.canal_preguntas (user_id, creado desc);

-- tablas ya creadas antes de las tareas: ampliar los tipos permitidos
alter table public.canal_publicaciones drop constraint if exists canal_publicaciones_tipo_check;
alter table public.canal_publicaciones add constraint canal_publicaciones_tipo_check check (tipo in ('aviso', 'charla', 'feria', 'beca', 'plazo', 'tarea'));
alter table public.canal_reacciones drop constraint if exists canal_reacciones_tipo_check;
alter table public.canal_reacciones add constraint canal_reacciones_tipo_check check (tipo in ('util', 'asistire', 'hecho'));

-- Nadie las lee ni escribe directamente desde la web: solo las funciones de abajo (y la administración).
do $$ declare t text; begin
  foreach t in array array['canal_publicaciones', 'canal_reacciones', 'canal_vistas', 'canal_preguntas'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from anon, authenticated', t);
    execute format('drop policy if exists %I on public.%I', t || '_admin', t);
    execute format('create policy %I on public.%I for all to authenticated using (public.es_admin()) with check (public.es_admin())', t || '_admin', t);
    execute format('grant select, insert, update on public.%I to authenticated', t);
  end loop;
end $$;

-- ---------- 2. ¿Quién es quién? ----------
-- ficha del estudiante en ESE colegio (null si no es estudiante suyo o fue retirado)
create or replace function public.canal_mi_ficha(p uuid) returns table(cliente_id uuid, curso text)
language sql stable security definer set search_path = public as $$
  select c.id, c.curso from clientes c
   where c.user_id = auth.uid() and c.membrete_id = p and c.eliminado_at is null
     and exists (select 1 from membretes m where m.id = p and m.activo)
     and not exists (select 1 from colegio_bloqueos b where b.membrete_id = p and b.user_id = auth.uid())
   limit 1
$$;

create or replace function public.canal_puede_publicar(p uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select public.es_admin() or public.es_miembro_colegio(p)
$$;

-- ¿la publicación va para este curso? (null o vacío = todo el colegio)
create or replace function public.canal_para_curso(pub_curso text, mi_curso text) returns boolean
language sql immutable as $$
  select coalesce(nullif(trim(pub_curso), ''), '') = '' or lower(trim(pub_curso)) = lower(trim(coalesce(mi_curso, '')))
$$;

-- ---------- 3. DECE: publicar, editar, fijar, retirar ----------
create or replace function public.canal_guardar(p_membrete uuid, p_id uuid, p_tipo text, p_titulo text, p_cuerpo text,
  p_fecha timestamptz default null, p_lugar text default null, p_enlace text default null, p_foto int default 0,
  p_curso text default null, p_fijada boolean default false)
returns uuid language plpgsql security definer set search_path = public as $$
declare v uuid; n int; e text := nullif(trim(coalesce(p_enlace, '')), ''); nom text;
begin
  if not public.canal_puede_publicar(p_membrete) then raise exception 'No tienes permiso para publicar en este colegio.'; end if;
  if p_tipo not in ('aviso', 'charla', 'feria', 'beca', 'plazo', 'tarea') then raise exception 'Elige el tipo de publicación.'; end if;
  if char_length(trim(coalesce(p_titulo, ''))) < 4 then raise exception 'Escribe un título (mínimo 4 letras).'; end if;
  if char_length(trim(coalesce(p_titulo, ''))) > 120 then raise exception 'El título es demasiado largo (máximo 120).'; end if;
  if char_length(coalesce(p_cuerpo, '')) > 2000 then raise exception 'El texto es demasiado largo (máximo 2000).'; end if;
  if e is not null and e !~* '^https?://' then e := 'https://' || e; end if;
  if e is not null then e := regexp_replace(e, '^http://', 'https://', 'i'); end if;
  if e is not null and e !~* '^https://[^\s/$.?#][^\s]*\.[^\s]+$' then raise exception 'El enlace no parece una dirección web válida.'; end if;
  if p_tipo = 'tarea' and p_fecha is null then raise exception 'Pon la fecha de entrega de la tarea.'; end if;
  if p_tipo in ('charla', 'feria', 'plazo') and p_fecha is null then raise exception 'Pon la fecha: los estudiantes la necesitan para no perdérsela.'; end if;
  select coalesce(nullif(trim(cm.nombre), ''), split_part(cm.email, '@', 1)) into nom from colegio_miembros cm
   where cm.membrete_id = p_membrete and cm.email = lower(auth.email()) limit 1;
  if p_id is null then
    select count(*) into n from canal_publicaciones where membrete_id = p_membrete and creado > now() - interval '1 day';
    if n >= 30 then raise exception 'Has llegado al máximo de 30 publicaciones en un día. Vuelve a intentarlo mañana.'; end if;
    insert into canal_publicaciones (membrete_id, autor_user, autor_nombre, tipo, titulo, cuerpo, fecha, lugar, enlace, foto, curso, fijada)
    values (p_membrete, auth.uid(), coalesce(nom, 'Orientación'), p_tipo, trim(p_titulo), trim(coalesce(p_cuerpo, '')), p_fecha,
            nullif(trim(coalesce(p_lugar, '')), ''), e, greatest(0, least(9, coalesce(p_foto, 0))), nullif(trim(coalesce(p_curso, '')), ''), coalesce(p_fijada, false))
    returning id into v;
  else
    update canal_publicaciones set tipo = p_tipo, titulo = trim(p_titulo), cuerpo = trim(coalesce(p_cuerpo, '')), fecha = p_fecha,
      lugar = nullif(trim(coalesce(p_lugar, '')), ''), enlace = e, foto = greatest(0, least(9, coalesce(p_foto, 0))),
      curso = nullif(trim(coalesce(p_curso, '')), ''), fijada = coalesce(p_fijada, false), editado = now()
     where id = p_id and membrete_id = p_membrete returning id into v;
    if v is null then raise exception 'No encontramos esa publicación.'; end if;
  end if;
  return v;
end $$;

-- fijar arriba, retirar (ocultar) o recuperar. p_accion: 'fijar' | 'desfijar' | 'retirar' | 'recuperar'
create or replace function public.canal_accion(p_id uuid, p_accion text) returns boolean
language plpgsql security definer set search_path = public as $$
declare m uuid;
begin
  select membrete_id into m from canal_publicaciones where id = p_id;
  if m is null or not public.canal_puede_publicar(m) then raise exception 'No tienes permiso.'; end if;
  if p_accion = 'fijar' then update canal_publicaciones set fijada = true where id = p_id;
  elsif p_accion = 'desfijar' then update canal_publicaciones set fijada = false where id = p_id;
  elsif p_accion = 'retirar' then update canal_publicaciones set retirado_at = now(), fijada = false where id = p_id;
  elsif p_accion = 'recuperar' then update canal_publicaciones set retirado_at = null where id = p_id;
  else raise exception 'Acción no válida.'; end if;
  return true;
end $$;

-- ---------- 4. Lista del canal (DECE y estudiantes, cada uno ve lo suyo) ----------
create or replace function public.canal_listar(p_membrete uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare f record; dece boolean := public.canal_puede_publicar(p_membrete); total int;
begin
  if dece then
    select count(*) into total from clientes where membrete_id = p_membrete and eliminado_at is null;
    return jsonb_build_object('rol', 'dece', 'estudiantes', total, 'publicaciones', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id', p.id, 'tipo', p.tipo, 'titulo', p.titulo, 'cuerpo', p.cuerpo, 'fecha', p.fecha, 'lugar', p.lugar, 'enlace', p.enlace,
        'foto', p.foto, 'curso', p.curso, 'fijada', p.fijada, 'creado', p.creado, 'editado', p.editado, 'retirado', p.retirado_at is not null,
        'autor', p.autor_nombre,
        'vistas', (select count(*) from canal_vistas v where v.publicacion_id = p.id),
        'util', (select count(*) from canal_reacciones r where r.publicacion_id = p.id and r.tipo = 'util'),
        'asistire', (select count(*) from canal_reacciones r where r.publicacion_id = p.id and r.tipo = 'asistire'),
        'asistentes', (select coalesce(jsonb_agg(jsonb_build_object('nombre', c.nombre, 'curso', c.curso) order by c.nombre), '[]'::jsonb)
                         from canal_reacciones r join clientes c on c.id = r.cliente_id
                        where r.publicacion_id = p.id and r.tipo = 'asistire' and c.membrete_id = p_membrete and c.eliminado_at is null),
        'preguntas', (select count(*) from canal_preguntas q where q.publicacion_id = p.id and q.oculta_at is null),
        'hecho', (select count(*) from canal_reacciones r join clientes c on c.id = r.cliente_id
                   where r.publicacion_id = p.id and r.tipo = 'hecho' and c.membrete_id = p_membrete and c.eliminado_at is null),
        'destinatarios', case when p.tipo = 'tarea' then (select count(*) from clientes c where c.membrete_id = p_membrete and c.eliminado_at is null
                           and public.canal_para_curso(p.curso, c.curso)) end,
        'hicieron', case when p.tipo = 'tarea' then (select coalesce(jsonb_agg(jsonb_build_object('nombre', c.nombre, 'curso', c.curso, 'cuando', r.creado, 'cliente', c.id) order by r.creado), '[]'::jsonb)
                      from canal_reacciones r join clientes c on c.id = r.cliente_id
                     where r.publicacion_id = p.id and r.tipo = 'hecho' and c.membrete_id = p_membrete and c.eliminado_at is null) end,
        'faltan', case when p.tipo = 'tarea' then (select coalesce(jsonb_agg(jsonb_build_object('nombre', c.nombre, 'curso', c.curso) order by c.nombre), '[]'::jsonb)
                    from clientes c where c.membrete_id = p_membrete and c.eliminado_at is null and public.canal_para_curso(p.curso, c.curso)
                     and not exists (select 1 from canal_reacciones r where r.publicacion_id = p.id and r.tipo = 'hecho' and r.cliente_id = c.id)) end
      ) order by p.retirado_at is not null, p.fijada desc, p.creado desc)
      from canal_publicaciones p where p.membrete_id = p_membrete), '[]'::jsonb));
  end if;
  select * into f from public.canal_mi_ficha(p_membrete);
  if f.cliente_id is null then raise exception 'sin permiso'; end if;
  return jsonb_build_object('rol', 'estudiante', 'publicaciones', coalesce((
    select jsonb_agg(jsonb_build_object(
      'id', p.id, 'tipo', p.tipo, 'titulo', p.titulo, 'cuerpo', p.cuerpo, 'fecha', p.fecha, 'lugar', p.lugar, 'enlace', p.enlace,
      'foto', p.foto, 'fijada', p.fijada, 'creado', p.creado, 'editado', p.editado, 'autor', p.autor_nombre,
      'util', (select count(*) from canal_reacciones r where r.publicacion_id = p.id and r.tipo = 'util'),
      'asistire', (select count(*) from canal_reacciones r where r.publicacion_id = p.id and r.tipo = 'asistire'),
      'mi_util', exists (select 1 from canal_reacciones r where r.publicacion_id = p.id and r.user_id = auth.uid() and r.tipo = 'util'),
      'mi_asistire', exists (select 1 from canal_reacciones r where r.publicacion_id = p.id and r.user_id = auth.uid() and r.tipo = 'asistire'),
      'mi_hecho', exists (select 1 from canal_reacciones r where r.publicacion_id = p.id and r.user_id = auth.uid() and r.tipo = 'hecho'),
      'vista', exists (select 1 from canal_vistas v where v.publicacion_id = p.id and v.user_id = auth.uid()),
      'faq', (select coalesce(jsonb_agg(jsonb_build_object('p', coalesce(q.texto_publico, q.texto), 'r', q.respuesta) order by q.respondida_at), '[]'::jsonb)
                from canal_preguntas q where q.publicacion_id = p.id and q.publica and q.respuesta is not null and q.oculta_at is null)
    ) order by p.fijada desc, p.creado desc)
    from canal_publicaciones p
   where p.membrete_id = p_membrete and p.retirado_at is null and public.canal_para_curso(p.curso, f.curso)), '[]'::jsonb),
   'faq_general', coalesce((select jsonb_agg(jsonb_build_object('p', coalesce(q.texto_publico, q.texto), 'r', q.respuesta) order by q.respondida_at desc)
      from canal_preguntas q where q.membrete_id = p_membrete and q.publicacion_id is null and q.publica and q.respuesta is not null and q.oculta_at is null), '[]'::jsonb));
end $$;

-- colegio del estudiante y cuántas novedades tiene sin ver (para el menú y el inicio del portal)
create or replace function public.canal_mi_colegio() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare c record; f record;
begin
  select m.id, m.nombre_marca, m.subtitulo, m.escudo_url, m.color_acento into c
    from clientes cl join membretes m on m.id = cl.membrete_id
   where cl.user_id = auth.uid() and cl.eliminado_at is null and m.activo and coalesce(m.codigo, '') <> ''
     and not exists (select 1 from colegio_bloqueos b where b.membrete_id = m.id and b.user_id = auth.uid())
   limit 1;
  if c.id is null then return null; end if;
  select * into f from public.canal_mi_ficha(c.id);
  return jsonb_build_object('id', c.id, 'nombre', c.nombre_marca, 'subtitulo', c.subtitulo, 'escudo', c.escudo_url, 'color', c.color_acento,
    'nuevas', (select count(*) from canal_publicaciones p where p.membrete_id = c.id and p.retirado_at is null and public.canal_para_curso(p.curso, f.curso)
                 and not exists (select 1 from canal_vistas v where v.publicacion_id = p.id and v.user_id = auth.uid())),
    'respuestas', (select count(*) from canal_preguntas q where q.user_id = auth.uid() and q.membrete_id = c.id and not q.leida and q.oculta_at is null),
    'tareas', (select count(*) from canal_publicaciones p where p.membrete_id = c.id and p.tipo = 'tarea' and p.retirado_at is null and public.canal_para_curso(p.curso, f.curso)
                 and not exists (select 1 from canal_reacciones r where r.publicacion_id = p.id and r.user_id = auth.uid() and r.tipo = 'hecho')));
end $$;

-- ---------- 5. Estudiante: ver, reaccionar, preguntar ----------
create or replace function public.canal_marcar_vistas(p_ids uuid[]) returns int
language plpgsql security definer set search_path = public as $$
declare n int;
begin
  insert into canal_vistas (publicacion_id, user_id)
  select p.id, auth.uid() from canal_publicaciones p
   where p.id = any (coalesce(p_ids, '{}')) and p.retirado_at is null
     and exists (select 1 from public.canal_mi_ficha(p.membrete_id) f where public.canal_para_curso(p.curso, f.curso))
  on conflict do nothing;
  get diagnostics n = row_count;
  return n;
end $$;

create or replace function public.canal_reaccionar(p_id uuid, p_tipo text, p_on boolean) returns jsonb
language plpgsql security definer set search_path = public as $$
declare p record; f record;
begin
  if p_tipo not in ('util', 'asistire', 'hecho') then raise exception 'Reacción no válida.'; end if;
  select * into p from canal_publicaciones where id = p_id and retirado_at is null;
  if p.id is null then raise exception 'Esta publicación ya no está disponible.'; end if;
  select * into f from public.canal_mi_ficha(p.membrete_id);
  if f.cliente_id is null or not public.canal_para_curso(p.curso, f.curso) then raise exception 'sin permiso'; end if;
  if p_tipo = 'asistire' and p.tipo not in ('charla', 'feria') then raise exception 'Solo puedes apuntarte a charlas y ferias.'; end if;
  if p_tipo = 'hecho' and p.tipo <> 'tarea' then raise exception 'Solo las tareas se marcan como hechas.'; end if;
  if p_on then
    insert into canal_reacciones (publicacion_id, user_id, cliente_id, tipo) values (p_id, auth.uid(), f.cliente_id, p_tipo) on conflict do nothing;
  else
    delete from canal_reacciones where publicacion_id = p_id and user_id = auth.uid() and tipo = p_tipo;
  end if;
  return jsonb_build_object('total', (select count(*) from canal_reacciones where publicacion_id = p_id and tipo = p_tipo), 'mio', p_on);
end $$;

-- pregunta privada al DECE (de una publicación o general). Sin datos de contacto ni insultos.
create or replace function public.canal_preguntar(p_membrete uuid, p_publicacion uuid, p_texto text) returns uuid
language plpgsql security definer set search_path = public, extensions as $$
declare f record; t text := regexp_replace(trim(coalesce(p_texto, '')), '\s+', ' ', 'g'); m text; n int; v uuid;
begin
  select * into f from public.canal_mi_ficha(p_membrete);
  if f.cliente_id is null then raise exception 'Solo los estudiantes de este colegio pueden preguntar aquí.'; end if;
  if p_publicacion is not null and not exists (select 1 from canal_publicaciones p where p.id = p_publicacion and p.membrete_id = p_membrete
       and p.retirado_at is null and public.canal_para_curso(p.curso, f.curso)) then
    raise exception 'Esta publicación ya no está disponible.';
  end if;
  if char_length(t) < 5 then raise exception 'Escribe tu pregunta (mínimo 5 letras).'; end if;
  if char_length(t) > 600 then raise exception 'Tu pregunta es demasiado larga (máximo 600).'; end if;
  m := public.moderar_texto(t);
  if m = 'datos_personales' then raise exception 'Por tu seguridad, no pongas teléfonos, correos, enlaces ni redes sociales. Tu orientador ya sabe quién eres.'; end if;
  if m = 'lenguaje' then raise exception 'Tu pregunta tiene palabras que no se permiten. Escríbela de otra forma, por favor.'; end if;
  select count(*) into n from canal_preguntas where user_id = auth.uid() and creado > now() - interval '1 day';
  if n >= 10 then raise exception 'Has hecho 10 preguntas hoy. Espera a que te respondan y vuelve mañana.'; end if;
  if exists (select 1 from canal_preguntas where user_id = auth.uid() and lower(texto) = lower(t) and creado > now() - interval '7 days') then
    raise exception 'Ya enviaste esta misma pregunta. Te responderán pronto.';
  end if;
  insert into canal_preguntas (membrete_id, publicacion_id, user_id, cliente_id, texto) values (p_membrete, p_publicacion, auth.uid(), f.cliente_id, t)
  returning id into v;
  return v;
end $$;

create or replace function public.canal_mis_preguntas(p_membrete uuid) returns jsonb
language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', q.id, 'texto', q.texto, 'respuesta', q.respuesta, 'respondida', q.respondida_at,
           'creado', q.creado, 'nueva', not q.leida, 'publica', q.publica,
           'sobre', (select p.titulo from canal_publicaciones p where p.id = q.publicacion_id))
         order by coalesce(q.respondida_at, q.creado) desc), '[]'::jsonb)
    from canal_preguntas q
   where q.user_id = auth.uid() and q.membrete_id = p_membrete and q.oculta_at is null
$$;

create or replace function public.canal_respuestas_leidas(p_membrete uuid) returns int
language plpgsql security definer set search_path = public as $$
declare n int;
begin
  update canal_preguntas set leida = true where user_id = auth.uid() and membrete_id = p_membrete and not leida;
  get diagnostics n = row_count; return n;
end $$;

-- ---------- 6. DECE: preguntas recibidas ----------
create or replace function public.canal_preguntas_dece(p_membrete uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
begin
  if not public.canal_puede_publicar(p_membrete) then raise exception 'sin permiso'; end if;
  return coalesce((select jsonb_agg(jsonb_build_object('id', q.id, 'texto', q.texto, 'respuesta', q.respuesta, 'respondida', q.respondida_at,
      'por', q.respondida_por, 'publica', q.publica, 'texto_publico', q.texto_publico, 'creado', q.creado, 'oculta', q.oculta_at is not null,
      'estudiante', c.nombre, 'curso', c.curso,
      'sobre', (select p.titulo from canal_publicaciones p where p.id = q.publicacion_id))
    order by (q.respuesta is null and q.oculta_at is null) desc, q.creado desc)
    from canal_preguntas q left join clientes c on c.id = q.cliente_id
   where q.membrete_id = p_membrete), '[]'::jsonb);
end $$;

-- responder (y opcionalmente publicar sin nombre, con el texto de la pregunta que el DECE quiera)
create or replace function public.canal_responder(p_id uuid, p_respuesta text, p_publica boolean default false, p_texto_publico text default null)
returns boolean language plpgsql security definer set search_path = public as $$
declare q record; r text := trim(coalesce(p_respuesta, '')); tp text := nullif(trim(coalesce(p_texto_publico, '')), '');
begin
  select * into q from canal_preguntas where id = p_id;
  if q.id is null or not public.canal_puede_publicar(q.membrete_id) then raise exception 'No tienes permiso.'; end if;
  if char_length(r) < 2 then raise exception 'Escribe la respuesta.'; end if;
  if char_length(r) > 2000 then raise exception 'La respuesta es demasiado larga (máximo 2000).'; end if;
  if tp is not null and char_length(tp) > 600 then raise exception 'La pregunta publicada es demasiado larga (máximo 600).'; end if;
  update canal_preguntas set respuesta = r, respondida_at = now(), respondida_por = coalesce((select nullif(trim(nombre), '') from colegio_miembros
      where membrete_id = q.membrete_id and email = lower(auth.email()) limit 1), 'Orientación'),
    publica = coalesce(p_publica, false), texto_publico = tp,
    leida = case when q.respuesta is distinct from r then false else leida end
   where id = p_id;
  return true;
end $$;

create or replace function public.canal_ocultar_pregunta(p_id uuid, p_ocultar boolean default true) returns boolean
language plpgsql security definer set search_path = public as $$
declare m uuid;
begin
  select membrete_id into m from canal_preguntas where id = p_id;
  if m is null or not public.canal_puede_publicar(m) then raise exception 'No tienes permiso.'; end if;
  update canal_preguntas set oculta_at = case when p_ocultar then now() else null end, publica = case when p_ocultar then false else publica end where id = p_id;
  return true;
end $$;

-- cuántas preguntas sin responder tiene el DECE (aviso en el panel)
create or replace function public.canal_pendientes(p_membrete uuid) returns int
language sql stable security definer set search_path = public as $$
  select case when public.canal_puede_publicar(p_membrete)
    then (select count(*)::int from canal_preguntas where membrete_id = p_membrete and respuesta is null and oculta_at is null) else 0 end
$$;

-- ---------- 7. Permisos de ejecución ----------
do $$ declare f text; begin
  foreach f in array array[
    'canal_mi_ficha(uuid)', 'canal_puede_publicar(uuid)', 'canal_para_curso(text,text)',
    'canal_guardar(uuid,uuid,text,text,text,timestamptz,text,text,int,text,boolean)', 'canal_accion(uuid,text)',
    'canal_listar(uuid)', 'canal_mi_colegio()', 'canal_marcar_vistas(uuid[])', 'canal_reaccionar(uuid,text,boolean)',
    'canal_preguntar(uuid,uuid,text)', 'canal_mis_preguntas(uuid)', 'canal_respuestas_leidas(uuid)',
    'canal_preguntas_dece(uuid)', 'canal_responder(uuid,text,boolean,text)', 'canal_ocultar_pregunta(uuid,boolean)', 'canal_pendientes(uuid)'] loop
    execute 'revoke all on function public.' || f || ' from public, anon';
    execute 'grant execute on function public.' || f || ' to authenticated';
  end loop;
end $$;
