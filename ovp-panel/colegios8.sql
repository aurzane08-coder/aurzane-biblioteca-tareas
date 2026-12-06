-- Colegios, octava parte (07/12/2026). Re-ejecutable. Seguridad del panel del colegio.
-- Antes bastaba con tener una cuenta AURZANE ID con el correo dado de alta. Como el registro con correo no pide confirmarlo,
-- alguien podría crear antes una cuenta con el correo del DECE de un colegio y entrar a su panel.
-- Ahora cada acceso se activa una sola vez y queda atado a UNA cuenta (user_id):
--   · con el enlace personal del correo de bienvenida («Ya tienes acceso a AURZANE OVP»), que solo recibe el dueño del correo; o
--   · entrando con Google, que ya comprobó que el correo es suyo.
-- Los accesos que ya tenían cuenta al aplicar esto quedan activados con esa cuenta.
-- Cada persona solo ve los colegios en los que la administración dio de alta su correo; la administración ve todos.

alter table public.colegio_miembros add column if not exists user_id uuid references auth.users(id) on delete set null;
alter table public.colegio_miembros add column if not exists activado_at timestamptz;
alter table public.colegio_miembros add column if not exists token_activacion text;
alter table public.colegio_miembros alter column token_activacion set default encode(extensions.gen_random_bytes(18), 'hex');
update public.colegio_miembros set token_activacion = encode(extensions.gen_random_bytes(18), 'hex') where token_activacion is null;

-- quien ya tenía cuenta con ese correo queda activado con ella
update public.colegio_miembros cm set user_id = u.id, activado_at = coalesce(cm.activado_at, now())
  from auth.users u where cm.user_id is null and lower(u.email) = cm.email;

-- el enlace de activación no lo puede leer nadie desde la web, ni siquiera el propio miembro
revoke select on public.colegio_miembros from authenticated;
grant select (email, membrete_id, nombre, rol, creado, user_id, activado_at) on public.colegio_miembros to authenticated;

-- miembro = correo dado de alta + acceso activado con ESTA cuenta
create or replace function public.es_miembro_colegio(p uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from colegio_miembros
                  where membrete_id = p and email = lower(auth.email()) and user_id = auth.uid())
$$;

drop function if exists public.colegio_mis_colegios();
create or replace function public.colegio_mis_colegios()
returns table(id uuid, nombre text, subtitulo text, institucion text, codigo text, escudo_url text, color_acento text, rol text, enfoque text, activo boolean)
language sql stable security definer set search_path = public as $$
  select m.id, m.nombre_marca, m.subtitulo, m.institucion, m.codigo, m.escudo_url, m.color_acento, cm.rol, m.enfoque, m.activo
    from colegio_miembros cm join membretes m on m.id = cm.membrete_id
   where cm.email = lower(auth.email()) and cm.user_id = auth.uid() and m.activo
  union
  select m.id, m.nombre_marca, m.subtitulo, m.institucion, m.codigo, m.escudo_url, m.color_acento, 'admin', m.enfoque, m.activo
    from membretes m where public.es_admin() and coalesce(m.codigo, '') <> ''
$$;

-- activar: con el enlace del correo (token) o con una sesión de Google. Devuelve cuántos accesos activó.
create or replace function public.colegio_activar(p_token text default null) returns int
language plpgsql security definer set search_path = public as $$
declare n int := 0; k int := 0;
begin
  if auth.uid() is null or auth.email() is null then return 0; end if;
  if p_token is not null and length(p_token) >= 24 then
    update colegio_miembros set user_id = auth.uid(), activado_at = now()
     where token_activacion = p_token and email = lower(auth.email()) and user_id is null;
    get diagnostics n = row_count;
  end if;
  if exists (select 1 from jsonb_array_elements(coalesce(auth.jwt() -> 'amr', '[]'::jsonb)) a where a ->> 'method' = 'oauth')
     and coalesce(auth.jwt() -> 'app_metadata' -> 'providers', '[]'::jsonb) ? 'google' then
    update colegio_miembros set user_id = auth.uid(), activado_at = now()
     where email = lower(auth.email()) and user_id is null;
    get diagnostics k = row_count;
  end if;
  return n + k;
end $$;

-- ¿tiene esta cuenta accesos aprobados que aún no activó? (para explicarlo en el panel)
create or replace function public.colegio_pendiente() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from colegio_miembros where email = lower(auth.email()) and (user_id is null or user_id <> auth.uid()))
$$;

-- enlace personal de activación para el correo de bienvenida (solo administración; null si ya está activado)
create or replace function public.colegio_token(p_membrete uuid, p_email text) returns text
language plpgsql stable security definer set search_path = public as $$
declare t text;
begin
  if not public.es_admin() then raise exception 'sin permiso'; end if;
  select token_activacion into t from colegio_miembros where membrete_id = p_membrete and email = lower(trim(p_email)) and user_id is null;
  return t;
end $$;

revoke execute on function public.colegio_activar(text), public.colegio_pendiente(), public.colegio_token(uuid, text), public.colegio_mis_colegios() from public, anon;
grant execute on function public.colegio_activar(text), public.colegio_pendiente(), public.colegio_token(uuid, text), public.colegio_mis_colegios() to authenticated;

select email, membrete_id, user_id is not null as activado from public.colegio_miembros order by creado;
