-- 13/12/2026 · Canal del colegio: archivos adjuntos.
--  * El DECE adjunta material a cualquier publicación (la ficha de la tarea, un PDF de la beca…).
--  * En las tareas, cada estudiante sube su entrega; al subirla, la tarea queda «hecha» sola.
--  * Archivos en un bucket PRIVADO («canal»): se descargan con enlaces firmados de 2 minutos.
--    Ruta: <colegio>/<publicación>/material/<archivo>  ·  <colegio>/<publicación>/entregas/<usuario>/<archivo>
--  * Máximo 10 MB por archivo; solo PDF, Word, Excel, PowerPoint, imágenes y texto.
--  * Quién ve qué: el material, el DECE y los estudiantes a quienes va la publicación; cada entrega, su autor y el DECE.
-- Repetible.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('canal', 'canal', false, 10485760, array[
  'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'application/vnd.ms-powerpoint', 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
  'application/vnd.oasis.opendocument.text', 'image/jpeg', 'image/png', 'image/webp', 'image/heic', 'text/plain'])
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

create table if not exists public.canal_adjuntos (
  id uuid primary key default gen_random_uuid(),
  publicacion_id uuid not null references public.canal_publicaciones(id) on delete cascade,
  membrete_id uuid not null,
  clase text not null check (clase in ('material', 'entrega')),
  user_id uuid not null default auth.uid(),
  cliente_id uuid,
  ruta text not null unique,
  nombre text not null check (char_length(nombre) between 1 and 160),
  bytes int not null check (bytes between 1 and 10485760),
  creado timestamptz not null default now()
);
create index if not exists canal_adj_pub on public.canal_adjuntos (publicacion_id, clase);
alter table public.canal_adjuntos enable row level security;   -- sin políticas: solo se usa por las funciones de abajo

create or replace function public.uuid_o_nulo(t text) returns uuid
language plpgsql immutable as $$
begin return t::uuid; exception when others then return null; end $$;

-- ¿la publicación va para este estudiante? (es de su colegio, sigue publicada y es para su curso)
create or replace function public.canal_es_mi_pub(p_pub uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from canal_publicaciones p, lateral public.canal_mi_ficha(p.membrete_id) f
                  where p.id = p_pub and p.retirado_at is null and f.cliente_id is not null and public.canal_para_curso(p.curso, f.curso))
$$;

-- Permisos del bucket (las rutas mandan: carpeta 1 = colegio, 2 = publicación, 3 = material|entregas, 4 = usuario)
drop policy if exists "canal ver" on storage.objects;
drop policy if exists "canal subir" on storage.objects;
drop policy if exists "canal quitar" on storage.objects;
create policy "canal ver" on storage.objects for select to authenticated using (
  bucket_id = 'canal' and (
    public.canal_puede_publicar(public.uuid_o_nulo((storage.foldername(name))[1]))
    or ((storage.foldername(name))[3] = 'material' and public.canal_es_mi_pub(public.uuid_o_nulo((storage.foldername(name))[2])))
    or ((storage.foldername(name))[3] = 'entregas' and (storage.foldername(name))[4] = auth.uid()::text)));
-- (la comprobación va en una función con permisos propios: la tabla de publicaciones tiene RLS y la política no la vería)
create or replace function public.canal_puede_subir(p_ruta text) returns boolean
language sql stable security definer set search_path = public, storage as $$
  select exists (
    select 1 from public.canal_publicaciones p
     where p.id = public.uuid_o_nulo((storage.foldername(p_ruta))[2]) and p.membrete_id = public.uuid_o_nulo((storage.foldername(p_ruta))[1])
       and p.retirado_at is null
       and (((storage.foldername(p_ruta))[3] = 'material' and public.canal_puede_publicar(p.membrete_id))
         or ((storage.foldername(p_ruta))[3] = 'entregas' and p.tipo = 'tarea' and (storage.foldername(p_ruta))[4] = auth.uid()::text
             and public.canal_es_mi_pub(p.id))))
$$;
grant execute on function public.canal_puede_subir(text) to authenticated;
create policy "canal subir" on storage.objects for insert to authenticated with check (bucket_id = 'canal' and public.canal_puede_subir(name));
create policy "canal quitar" on storage.objects for delete to authenticated using (
  bucket_id = 'canal' and (owner_id = auth.uid()::text or public.canal_puede_publicar(public.uuid_o_nulo((storage.foldername(name))[1]))));

-- Registrar un archivo ya subido. La entrega marca la tarea como hecha.
create or replace function public.canal_adjuntar(p_pub uuid, p_clase text, p_ruta text, p_nombre text, p_bytes int) returns jsonb
language plpgsql security definer set search_path = public as $$
declare p record; f record; cli uuid; pre text; v uuid; n int;
begin
  select * into p from canal_publicaciones where id = p_pub and retirado_at is null;
  if p.id is null then raise exception 'Esta publicación ya no está disponible.'; end if;
  if p_clase = 'material' then
    if not public.canal_puede_publicar(p.membrete_id) then raise exception 'sin permiso'; end if;
    pre := p.membrete_id || '/' || p.id || '/material/';
    select count(*) into n from canal_adjuntos where publicacion_id = p.id and clase = 'material';
    if n >= 10 then raise exception 'Como mucho 10 archivos por publicación.'; end if;
  elsif p_clase = 'entrega' then
    if p.tipo <> 'tarea' then raise exception 'Solo se entregan archivos en las tareas.'; end if;
    select * into f from public.canal_mi_ficha(p.membrete_id);
    if f.cliente_id is null or not public.canal_para_curso(p.curso, f.curso) then raise exception 'sin permiso'; end if;
    cli := f.cliente_id;
    pre := p.membrete_id || '/' || p.id || '/entregas/' || auth.uid() || '/';
    select count(*) into n from canal_adjuntos where publicacion_id = p.id and clase = 'entrega' and user_id = auth.uid();
    if n >= 5 then raise exception 'Como mucho 5 archivos por entrega. Quita alguno para subir otro.'; end if;
  else raise exception 'Tipo de archivo no válido.'; end if;
  if left(coalesce(p_ruta, ''), length(pre)) <> pre or p_ruta like '%..%' then raise exception 'Ruta no válida.'; end if;
  if not exists (select 1 from storage.objects o where o.bucket_id = 'canal' and o.name = p_ruta and o.owner_id = auth.uid()::text) then
    raise exception 'El archivo no terminó de subirse. Inténtalo de nuevo.'; end if;
  insert into canal_adjuntos (publicacion_id, membrete_id, clase, cliente_id, ruta, nombre, bytes)
  values (p.id, p.membrete_id, p_clase, cli, p_ruta, left(trim(p_nombre), 160), p_bytes) returning id into v;
  if p_clase = 'entrega' then
    insert into canal_reacciones (publicacion_id, user_id, cliente_id, tipo) values (p.id, auth.uid(), cli, 'hecho') on conflict do nothing;
  end if;
  return jsonb_build_object('id', v);
end $$;

-- Archivos que ve cada uno en un colegio: el DECE todo (con el nombre de quien entrega); el estudiante el material de sus publicaciones y sus entregas.
create or replace function public.canal_adjuntos(p_membrete uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
begin
  if public.canal_puede_publicar(p_membrete) then
    return coalesce((select jsonb_agg(jsonb_build_object('id', a.id, 'pub', a.publicacion_id, 'clase', a.clase, 'ruta', a.ruta, 'nombre', a.nombre,
             'bytes', a.bytes, 'creado', a.creado, 'estudiante', c.nombre, 'curso', c.curso, 'cliente', a.cliente_id) order by a.creado)
      from canal_adjuntos a left join clientes c on c.id = a.cliente_id where a.membrete_id = p_membrete), '[]'::jsonb);
  end if;
  return coalesce((select jsonb_agg(jsonb_build_object('id', a.id, 'pub', a.publicacion_id, 'clase', a.clase, 'ruta', a.ruta, 'nombre', a.nombre,
           'bytes', a.bytes, 'creado', a.creado, 'mio', a.user_id = auth.uid()) order by a.creado)
    from canal_adjuntos a where a.membrete_id = p_membrete
     and ((a.clase = 'material' and public.canal_es_mi_pub(a.publicacion_id)) or (a.clase = 'entrega' and a.user_id = auth.uid()))), '[]'::jsonb);
end $$;

-- Quitar un archivo: su autor o el DECE. Devuelve la ruta para borrarla del bucket desde la página.
-- Si el estudiante quita su última entrega, la tarea vuelve a «pendiente».
create or replace function public.canal_adjunto_quitar(p_id uuid) returns text
language plpgsql security definer set search_path = public as $$
declare a record;
begin
  select * into a from canal_adjuntos where id = p_id;
  if a.id is null then return null; end if;
  if not (a.user_id = auth.uid() or public.canal_puede_publicar(a.membrete_id)) then raise exception 'sin permiso'; end if;
  delete from canal_adjuntos where id = p_id;
  if a.clase = 'entrega' and a.user_id = auth.uid()
     and not exists (select 1 from canal_adjuntos where publicacion_id = a.publicacion_id and clase = 'entrega' and user_id = a.user_id) then
    delete from canal_reacciones where publicacion_id = a.publicacion_id and user_id = a.user_id and tipo = 'hecho';
  end if;
  return a.ruta;
end $$;

revoke execute on function public.canal_adjuntar(uuid, text, text, text, int), public.canal_adjuntos(uuid), public.canal_adjunto_quitar(uuid),
  public.canal_es_mi_pub(uuid) from public, anon;
grant execute on function public.canal_adjuntar(uuid, text, text, text, int), public.canal_adjuntos(uuid), public.canal_adjunto_quitar(uuid),
  public.canal_es_mi_pub(uuid) to authenticated;
grant execute on function public.uuid_o_nulo(text) to authenticated;
