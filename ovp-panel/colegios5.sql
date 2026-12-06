-- Colegios, quinta parte (06/12/2026). Re-ejecutable. No borra nada.
-- El equipo de un colegio (las personas a las que la administración dio acceso en colegio_miembros) personaliza
-- desde ovp.aurzane.com/colegio.html su membrete: color, escudo y la firma de su orientador/a.
-- Se aplica al momento, queda registrado en membrete_cambios y la administración puede deshacerlo desde el admin.

alter table public.membretes add column if not exists firma_nombre text;
alter table public.membretes add column if not exists firma_cargo text;
alter table public.membretes add column if not exists firma_registro text;
alter table public.membretes add column if not exists firma_url text;

-- las columnas nuevas se leen como las demás (todas menos «codigo», ver colegios4.sql)
grant select (firma_nombre, firma_cargo, firma_registro, firma_url) on public.membretes to anon, authenticated;

create table if not exists public.membrete_cambios (
  id bigserial primary key,
  membrete_id uuid not null references public.membretes(id) on delete cascade,
  email text,
  antes jsonb not null,
  despues jsonb not null,
  deshecho timestamptz,
  creado timestamptz not null default now()
);
alter table public.membrete_cambios enable row level security;
drop policy if exists mc_admin on public.membrete_cambios;
create policy mc_admin on public.membrete_cambios for all to authenticated using (public.es_admin()) with check (public.es_admin());
drop policy if exists mc_propio on public.membrete_cambios;
create policy mc_propio on public.membrete_cambios for select to authenticated using (public.es_miembro_colegio(membrete_id));
revoke all on public.membrete_cambios from anon;
grant select, insert, update on public.membrete_cambios to authenticated;
grant usage, select on sequence public.membrete_cambios_id_seq to authenticated;

-- Lo que el colegio puede ver y cambiar de su membrete
create or replace function public.colegio_personalizacion(p_membrete uuid) returns jsonb
language sql stable security definer set search_path = public as $$
  select case when public.es_admin() or public.es_miembro_colegio(p_membrete) then
    (select jsonb_build_object('color_banda', m.color_banda, 'color_acento', m.color_acento, 'escudo_url', m.escudo_url,
       'firma_nombre', m.firma_nombre, 'firma_cargo', m.firma_cargo, 'firma_registro', m.firma_registro, 'firma_url', m.firma_url)
       from membretes m where m.id = p_membrete) end
$$;

create or replace function public.colegio_personalizar(p_membrete uuid, p_color text, p_escudo text,
  p_firma_nombre text, p_firma_cargo text, p_firma_registro text, p_firma_url text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare a jsonb; d jsonb; col text := lower(trim(coalesce(p_color, ''))); txt text;
  url_ok text := '^https://chtfpqwrrarfdjcivlad\.supabase\.co/storage/v1/object/public/escudos/';
begin
  if not (public.es_admin() or public.es_miembro_colegio(p_membrete)) then raise exception 'sin permiso'; end if;
  if not exists (select 1 from membretes where id = p_membrete and activo) then raise exception 'El colegio no está activo.'; end if;
  if col <> '' and col !~ '^#[0-9a-f]{6}$' then raise exception 'Color no válido.'; end if;
  if coalesce(p_escudo, '') <> '' and p_escudo !~ url_ok then raise exception 'Sube el escudo con el botón del panel.'; end if;
  if coalesce(p_firma_url, '') <> '' and p_firma_url !~ url_ok then raise exception 'Sube la firma con el botón del panel.'; end if;
  a := public.colegio_personalizacion(p_membrete);
  -- texto de la banda en blanco o negro según lo oscuro que sea el color
  if col <> '' then
    txt := case when (('x' || substr(col, 2, 2))::bit(8)::int * 299 + ('x' || substr(col, 4, 2))::bit(8)::int * 587 + ('x' || substr(col, 6, 2))::bit(8)::int * 114) / 1000 > 150
                then '#1A1A1A' else '#FFFFFF' end;
  end if;
  update membretes set
    color_banda = coalesce(nullif(col, ''), color_banda),
    color_acento = coalesce(nullif(col, ''), color_acento),
    color_texto_banda = coalesce(txt, color_texto_banda),
    escudo_url = nullif(trim(coalesce(p_escudo, '')), ''),
    firma_nombre = nullif(left(trim(coalesce(p_firma_nombre, '')), 120), ''),
    firma_cargo = nullif(left(trim(coalesce(p_firma_cargo, '')), 120), ''),
    firma_registro = nullif(left(trim(coalesce(p_firma_registro, '')), 120), ''),
    firma_url = nullif(trim(coalesce(p_firma_url, '')), '')
  where id = p_membrete;
  d := public.colegio_personalizacion(p_membrete);
  if a is distinct from d then
    insert into membrete_cambios (membrete_id, email, antes, despues) values (p_membrete, lower(auth.email()), a, d);
  end if;
  return d;
end $$;

-- La administración deshace un cambio: vuelve a dejar los valores de antes
create or replace function public.colegio_deshacer_cambio(p_cambio bigint) returns jsonb
language plpgsql security definer set search_path = public as $$
declare c membrete_cambios%rowtype;
begin
  if not public.es_admin() then raise exception 'sin permiso'; end if;
  select * into c from membrete_cambios where id = p_cambio;
  if not found then raise exception 'No encuentro ese cambio.'; end if;
  update membretes set color_banda = c.antes->>'color_banda', color_acento = c.antes->>'color_acento', escudo_url = c.antes->>'escudo_url',
    firma_nombre = c.antes->>'firma_nombre', firma_cargo = c.antes->>'firma_cargo', firma_registro = c.antes->>'firma_registro', firma_url = c.antes->>'firma_url'
   where id = c.membrete_id;
  update membrete_cambios set deshecho = now() where id = p_cambio;
  return c.antes;
end $$;

revoke execute on function public.colegio_personalizacion(uuid), public.colegio_personalizar(uuid, text, text, text, text, text, text),
  public.colegio_deshacer_cambio(bigint) from public, anon;
grant execute on function public.colegio_personalizacion(uuid), public.colegio_personalizar(uuid, text, text, text, text, text, text),
  public.colegio_deshacer_cambio(bigint) to authenticated;

-- El equipo del colegio puede subir imágenes solo a su carpeta: escudos/col/<id del colegio>/...
drop policy if exists escudos_colegio_subir on storage.objects;
create policy escudos_colegio_subir on storage.objects for insert to authenticated
  with check (bucket_id = 'escudos' and (storage.foldername(name))[1] = 'col'
              and (storage.foldername(name))[2] ~ '^[0-9a-f-]{36}$'
              and public.es_miembro_colegio(((storage.foldername(name))[2])::uuid));
