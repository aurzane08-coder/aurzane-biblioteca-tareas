-- Opiniones de universidades (07/12/2026, comunidad AURZANE). Re-ejecutable. Pegar entero en el SQL Editor de Supabase.
-- Qué hace:
--   · Cada persona con cuenta AURZANE ID puede dejar UNA opinión por universidad: nota general (1 a 5), cuatro aspectos
--     opcionales (enseñanza, ambiente, instalaciones, salidas laborales), su relación con la universidad y un texto.
--   · Nunca se publica quién la escribió: ni nombre, ni correo, ni identificador. Solo «Estudiante actual · 2026».
--   · Moderación automática al guardar (en la propia base de datos, sin poder saltársela desde la app):
--       - datos personales y contacto (correos, teléfonos, enlaces, @usuarios, «escríbeme por WhatsApp»): no se guarda;
--       - insultos y lenguaje ofensivo (lista palabras_bloqueadas, en español, portugués e inglés): no se guarda;
--       - palabras dudosas, texto en mayúsculas o caracteres repetidos: se guarda, pero queda en revisión (no se ve);
--       - límite: 5 opiniones al día por persona y una sola por universidad; textos repetidos, en revisión.
--   · Después, una revisión con IA (workflow comunidad-moderar.yml) puede ocultar lo que se haya escapado.
--   · Denuncias: con 3 denuncias de personas distintas, la opinión se oculta sola hasta que la administración la revise.
--   · «Útil»: cada persona puede marcar una vez cada opinión (no la suya).
--   · La administración (es_admin) revisa en aurzane.com/admin.html → Opiniones: publicar o retirar.
-- Al borrar la cuenta se borran sus opiniones, votos y denuncias (on delete cascade).

-- unaccent: si ya está instalada en otro esquema (public), se usa esa
create extension if not exists unaccent with schema extensions;

-- ---------- 1. Tablas ----------
create table if not exists public.opiniones (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null default auth.uid() references auth.users(id) on delete cascade,
  iso          text not null check (iso ~ '^[a-z]{2}$'),
  uni          text not null check (uni ~ '^[a-z0-9][a-z0-9-]{0,119}$'),
  relacion     text not null check (relacion in ('estudiante', 'egresado', 'futuro', 'familia')),
  anio         smallint check (anio between 1950 and 2100),
  general      smallint not null check (general between 1 and 5),
  ensenanza    smallint check (ensenanza between 1 and 5),
  ambiente     smallint check (ambiente between 1 and 5),
  instalaciones smallint check (instalaciones between 1 and 5),
  salidas      smallint check (salidas between 1 and 5),
  texto        text not null check (char_length(btrim(texto)) between 40 and 800),
  estado       text not null default 'publicada' check (estado in ('publicada', 'revision', 'retirada')),
  motivo       text,
  ia_revisada  boolean not null default false,
  utiles       integer not null default 0,
  creada       timestamptz not null default now(),
  editada      timestamptz,
  unique (user_id, iso, uni)
);
create index if not exists opiniones_uni_idx on public.opiniones (iso, uni, estado, creada desc);
create index if not exists opiniones_revision_idx on public.opiniones (estado, creada desc);
create index if not exists opiniones_ia_idx on public.opiniones (ia_revisada) where ia_revisada = false;

create table if not exists public.opinion_util (
  opinion  uuid not null references public.opiniones(id) on delete cascade,
  user_id  uuid not null default auth.uid() references auth.users(id) on delete cascade,
  creada   timestamptz not null default now(),
  primary key (opinion, user_id)
);

create table if not exists public.opinion_denuncias (
  opinion  uuid not null references public.opiniones(id) on delete cascade,
  user_id  uuid not null default auth.uid() references auth.users(id) on delete cascade,
  motivo   text not null check (motivo in ('ofensiva', 'datos_personales', 'falsa', 'spam', 'otra')),
  detalle  text check (char_length(detalle) <= 300),
  creada   timestamptz not null default now(),
  primary key (opinion, user_id)
);

-- palabras que no se publican (bloquear) o que mandan a revisión (revisar). Solo la administración las ve y cambia.
create table if not exists public.palabras_bloqueadas (
  palabra text primary key check (palabra = lower(palabra)),
  nivel   text not null default 'bloquear' check (nivel in ('bloquear', 'revisar'))
);

-- ---------- 2. Moderación ----------
create or replace function public.texto_normalizado(t text) returns text
language sql immutable set search_path = public, extensions as $$
  -- minúsculas, sin tildes y con los trucos habituales deshechos (4→a, 3→e, 1→i, 0→o, 5→s, @→a, $→s)
  select translate(lower(unaccent(coalesce(t, ''))), '43105@$', 'aeiosas')
$$;

-- devuelve null si el texto se puede publicar; si no, el motivo: 'datos_personales', 'lenguaje' o 'revisar:<causa>'
create or replace function public.moderar_texto(t text) returns text
language plpgsql stable security definer set search_path = public, extensions as $$
declare
  n text := texto_normalizado(t);
  letras text := regexp_replace(coalesce(t, ''), '[^[:alpha:]]', '', 'g');
  p record;
begin
  -- datos personales o de contacto (también protege a los menores: nadie deja cómo encontrarle)
  if t ~* '[a-z0-9._%+-]+\s*(@|\(at\)|\[at\]| arroba )\s*[a-z0-9.-]+\.[a-z]{2,}'
     or t ~* '(https?://|www\.)'
     or t ~ '\m[a-z0-9-]+\.(com|net|org|es|ec|pe|mx|co|ar|cl|br|info|io|me|ly|gg)\M'
     or t ~ '\+\s?\d' or t ~ '\d([().-]?\d){8,}' or t ~ '\m\d{3}\s\d{3}\s\d{3,4}\M'
     or t ~* '(^|\s)@[a-z0-9_.]{3,}'
     or n ~* '\m(whats?app|wasap|telegram|instagram|insta|tiktok|snapchat|discord|facebook|onlyfans)\M'
     or n ~* '\m(escribeme|escribime|llamame|mi numero|mi celular|mi telefono|mi correo|contactame|me escribes|agregame|me agregas)\M' then
    return 'datos_personales';
  end if;
  for p in select palabra, nivel from palabras_bloqueadas loop
    if n ~ ('(^|[^a-z])' || p.palabra || '([^a-z]|$)') then
      if p.nivel = 'bloquear' then return 'lenguaje'; end if;
      return 'revisar:palabra';
    end if;
  end loop;
  if length(letras) >= 20 and length(regexp_replace(letras, '[^[:upper:]]', '', 'g'))::numeric / length(letras) > 0.6 then return 'revisar:mayusculas'; end if;
  if t ~ '(.)\1{5,}' then return 'revisar:repeticion'; end if;
  return null;
end $$;

create or replace function public.opiniones_antes() returns trigger
language plpgsql security definer set search_path = public, extensions as $$
declare
  m text; admin boolean := coalesce(es_admin(), false);
begin
  -- cambios que hace la propia base de datos (contador de «útil», ocultar por denuncias): pasan tal cual
  if tg_op = 'UPDATE' and current_setting('aurzane.sistema', true) = '1' then return new; end if;
  if tg_op = 'INSERT' then
    if not admin then new.user_id := auth.uid(); end if;
    if new.user_id is null then raise exception 'sin_sesion' using errcode = 'P0001'; end if;
    if not admin and (select count(*) from opiniones where user_id = new.user_id and creada > now() - interval '24 hours') >= 5 then
      raise exception 'limite' using errcode = 'P0001';
    end if;
    new.creada := now(); new.utiles := 0; new.editada := null;
  else   -- UPDATE
    if not admin then
      -- quien la escribió solo puede cambiar su texto, sus notas, su relación y el año
      new.user_id := old.user_id; new.iso := old.iso; new.uni := old.uni; new.creada := old.creada; new.utiles := old.utiles;
      if old.estado = 'retirada' then raise exception 'retirada' using errcode = 'P0001'; end if;
      new.editada := now();
    elsif new.estado is distinct from old.estado then
      return new;   -- la administración publica o retira: no se vuelve a moderar
    end if;
    if new.texto is not distinct from old.texto and admin then return new; end if;
  end if;
  new.texto := btrim(regexp_replace(new.texto, '\s+', ' ', 'g'));
  m := moderar_texto(new.texto);
  if m in ('datos_personales', 'lenguaje') then raise exception '%', m using errcode = 'P0001'; end if;
  if m is null and exists (select 1 from opiniones o where o.id is distinct from new.id and texto_normalizado(o.texto) = texto_normalizado(new.texto)) then
    m := 'revisar:repetida';
  end if;
  if not admin or tg_op = 'INSERT' then
    new.estado := case when m is null then 'publicada' else 'revision' end;
    new.motivo := m;
    new.ia_revisada := false;
    -- una opinión oculta (denuncias, IA o revisión) no vuelve a publicarse sola al editarla: la revisa la administración
    if tg_op = 'UPDATE' and old.estado = 'revision' then new.estado := 'revision'; new.motivo := coalesce(m, old.motivo); end if;
  end if;
  return new;
end $$;

drop trigger if exists opiniones_antes on public.opiniones;
create trigger opiniones_antes before insert or update on public.opiniones for each row execute function public.opiniones_antes();

-- «útil»: una vez por persona, nunca en la propia; el contador lo lleva la base de datos
create or replace function public.opinion_util_cuenta() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    new.user_id := auth.uid();
    if new.user_id is null then raise exception 'sin_sesion' using errcode = 'P0001'; end if;
    if exists (select 1 from opiniones where id = new.opinion and user_id = new.user_id) then raise exception 'propia' using errcode = 'P0001'; end if;
    if not exists (select 1 from opiniones where id = new.opinion and estado = 'publicada') then raise exception 'no_disponible' using errcode = 'P0001'; end if;
    return new;
  end if;
  return old;
end $$;
create or replace function public.opinion_util_despues() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  perform set_config('aurzane.sistema', '1', true);
  update opiniones set utiles = (select count(*) from opinion_util where opinion = coalesce(new.opinion, old.opinion)) where id = coalesce(new.opinion, old.opinion);
  perform set_config('aurzane.sistema', '', true);
  return null;
end $$;
drop trigger if exists opinion_util_antes on public.opinion_util;
create trigger opinion_util_antes before insert on public.opinion_util for each row execute function public.opinion_util_cuenta();
drop trigger if exists opinion_util_despues on public.opinion_util;
create trigger opinion_util_despues after insert or delete on public.opinion_util for each row execute function public.opinion_util_despues();

-- denuncias: con 3 de personas distintas, la opinión se oculta hasta que la administración la revise
create or replace function public.opinion_denuncia_antes() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  new.user_id := auth.uid();
  if new.user_id is null then raise exception 'sin_sesion' using errcode = 'P0001'; end if;
  if exists (select 1 from opiniones where id = new.opinion and user_id = new.user_id) then raise exception 'propia' using errcode = 'P0001'; end if;
  new.detalle := nullif(btrim(new.detalle), '');
  new.creada := now();
  return new;
end $$;
create or replace function public.opinion_denuncia_despues() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if (select count(*) from opinion_denuncias where opinion = new.opinion) >= 3 or new.motivo = 'datos_personales' then
    perform set_config('aurzane.sistema', '1', true);
    update opiniones set estado = 'revision', motivo = 'denuncias' where id = new.opinion and estado = 'publicada';
    perform set_config('aurzane.sistema', '', true);
  end if;
  return null;
end $$;
drop trigger if exists opinion_denuncia_antes on public.opinion_denuncias;
create trigger opinion_denuncia_antes before insert on public.opinion_denuncias for each row execute function public.opinion_denuncia_antes();
drop trigger if exists opinion_denuncia_despues on public.opinion_denuncias;
create trigger opinion_denuncia_despues after insert on public.opinion_denuncias for each row execute function public.opinion_denuncia_despues();

-- ---------- 3. Permisos (RLS) ----------
alter table public.opiniones enable row level security;
alter table public.opinion_util enable row level security;
alter table public.opinion_denuncias enable row level security;
alter table public.palabras_bloqueadas enable row level security;

-- la tabla no se lee directamente desde la web (tiene user_id): se lee por las vistas de abajo, que no lo muestran
revoke all on public.opiniones, public.opinion_util, public.opinion_denuncias, public.palabras_bloqueadas from anon, authenticated;
grant insert (iso, uni, relacion, anio, general, ensenanza, ambiente, instalaciones, salidas, texto) on public.opiniones to authenticated;
grant update (relacion, anio, general, ensenanza, ambiente, instalaciones, salidas, texto) on public.opiniones to authenticated;
grant delete on public.opiniones to authenticated;
grant select (id, user_id, estado) on public.opiniones to authenticated;   -- lo mínimo para que insert/update/delete devuelvan su fila
grant insert (opinion), delete on public.opinion_util to authenticated;
grant select (opinion, user_id) on public.opinion_util to authenticated;
grant insert (opinion, motivo, detalle) on public.opinion_denuncias to authenticated;

drop policy if exists op_ver on public.opiniones;
create policy op_ver on public.opiniones for select to authenticated using (user_id = auth.uid() or es_admin());
drop policy if exists op_nueva on public.opiniones;
create policy op_nueva on public.opiniones for insert to authenticated with check (user_id = auth.uid() or es_admin());
drop policy if exists op_editar on public.opiniones;
create policy op_editar on public.opiniones for update to authenticated using (user_id = auth.uid() or es_admin()) with check (user_id = auth.uid() or es_admin());
drop policy if exists op_borrar on public.opiniones;
create policy op_borrar on public.opiniones for delete to authenticated using (user_id = auth.uid() or es_admin());

drop policy if exists util_ver on public.opinion_util;
create policy util_ver on public.opinion_util for select to authenticated using (user_id = auth.uid());
drop policy if exists util_nuevo on public.opinion_util;
create policy util_nuevo on public.opinion_util for insert to authenticated with check (user_id = auth.uid());
drop policy if exists util_quitar on public.opinion_util;
create policy util_quitar on public.opinion_util for delete to authenticated using (user_id = auth.uid());

drop policy if exists den_nueva on public.opinion_denuncias;
create policy den_nueva on public.opinion_denuncias for insert to authenticated with check (user_id = auth.uid());
drop policy if exists den_admin on public.opinion_denuncias;
create policy den_admin on public.opinion_denuncias for select to authenticated using (es_admin());

drop policy if exists pal_admin on public.palabras_bloqueadas;
create policy pal_admin on public.palabras_bloqueadas for all to authenticated using (es_admin()) with check (es_admin());
grant select, insert, update, delete on public.palabras_bloqueadas to authenticated;   -- la política deja solo a la administración

-- ---------- 4. Lectura pública (sin datos de quién escribe) ----------
create or replace view public.opiniones_publicas as
  select o.id, o.iso, o.uni, o.relacion, o.anio, o.general, o.ensenanza, o.ambiente, o.instalaciones, o.salidas,
         o.texto, o.utiles, o.creada, o.editada,
         (o.user_id = auth.uid()) as mia,
         exists (select 1 from opinion_util u where u.opinion = o.id and u.user_id = auth.uid()) as marcada_util
    from opiniones o
   where o.estado = 'publicada';
-- la propia opinión aunque esté en revisión (para que su autor sepa en qué estado está)
create or replace view public.mi_opinion as
  select o.id, o.iso, o.uni, o.relacion, o.anio, o.general, o.ensenanza, o.ambiente, o.instalaciones, o.salidas,
         o.texto, o.estado, o.creada, o.editada
    from opiniones o
   where o.user_id = auth.uid();
create or replace view public.opiniones_resumen as
  select iso, uni, count(*)::int as n, round(avg(general), 2) as general,
         round(avg(ensenanza), 2) as ensenanza, round(avg(ambiente), 2) as ambiente,
         round(avg(instalaciones), 2) as instalaciones, round(avg(salidas), 2) as salidas,
         count(*) filter (where general >= 4)::int as positivas
    from opiniones where estado = 'publicada' group by iso, uni;
grant select on public.opiniones_publicas, public.opiniones_resumen to anon, authenticated;
grant select on public.mi_opinion to authenticated;

-- ---------- 5. Administración ----------
create or replace function public.admin_opiniones(p_estado text default 'revision', p_limite int default 100)
returns table (id uuid, iso text, uni text, relacion text, anio smallint, general smallint, texto text, estado text, motivo text,
               denuncias bigint, detalle_denuncias text, creada timestamptz, utiles int)
language plpgsql stable security definer set search_path = public as $$
begin
  if not es_admin() then raise exception 'solo_admin' using errcode = 'P0001'; end if;
  return query
    select o.id, o.iso, o.uni, o.relacion, o.anio, o.general, o.texto, o.estado, o.motivo,
           (select count(*) from opinion_denuncias d where d.opinion = o.id),
           (select string_agg(d.motivo || coalesce(': ' || d.detalle, ''), ' | ') from opinion_denuncias d where d.opinion = o.id),
           o.creada, o.utiles
      from opiniones o
     where p_estado is null or o.estado = p_estado
     order by o.creada desc limit least(greatest(p_limite, 1), 500);
end $$;
create or replace function public.admin_moderar_opinion(p_id uuid, p_estado text, p_motivo text default null)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not es_admin() then raise exception 'solo_admin' using errcode = 'P0001'; end if;
  if p_estado not in ('publicada', 'retirada', 'revision') then raise exception 'estado' using errcode = 'P0001'; end if;
  update opiniones set estado = p_estado, motivo = coalesce(p_motivo, case when p_estado = 'publicada' then null else motivo end), ia_revisada = true
   where id = p_id;
  if p_estado = 'publicada' then delete from opinion_denuncias where opinion = p_id; end if;   -- revisada: las denuncias ya se atendieron
end $$;
revoke all on function public.admin_opiniones(text, int), public.admin_moderar_opinion(uuid, text, text) from public, anon;
grant execute on function public.admin_opiniones(text, int), public.admin_moderar_opinion(uuid, text, text) to authenticated;
revoke all on function public.moderar_texto(text) from public, anon, authenticated;

-- ---------- 6. Palabras que no se publican (español, portugués e inglés). Se pueden añadir más desde el admin. ----------
insert into public.palabras_bloqueadas (palabra, nivel) values
  ('hijo de puta', 'bloquear'), ('hijueputa', 'bloquear'), ('hijoputa', 'bloquear'), ('puta', 'bloquear'), ('puto', 'bloquear'), ('putas', 'bloquear'),
  ('putos', 'bloquear'), ('mierda', 'bloquear'), ('cabron', 'bloquear'), ('cabrona', 'bloquear'), ('cabrones', 'bloquear'), ('pendejo', 'bloquear'),
  ('pendeja', 'bloquear'), ('pendejos', 'bloquear'), ('gilipollas', 'bloquear'), ('imbecil', 'bloquear'), ('imbeciles', 'bloquear'), ('idiota', 'revisar'),
  ('idiotas', 'revisar'), ('estupido', 'revisar'), ('estupida', 'revisar'), ('estupidos', 'revisar'), ('subnormal', 'bloquear'), ('retrasado', 'bloquear'),
  ('retrasada', 'bloquear'), ('mongolo', 'bloquear'), ('maricon', 'bloquear'), ('marica', 'bloquear'), ('maricones', 'bloquear'), ('joto', 'bloquear'),
  ('puton', 'bloquear'), ('zorra', 'bloquear'), ('perra', 'bloquear'), ('cono', 'bloquear'), ('verga', 'bloquear'), ('vergas', 'bloquear'),
  ('chingada', 'bloquear'), ('chingar', 'bloquear'), ('chingado', 'bloquear'), ('chingue', 'bloquear'), ('pinche', 'bloquear'), ('culero', 'bloquear'),
  ('culera', 'bloquear'), ('culo', 'revisar'), ('mamon', 'bloquear'), ('mamona', 'bloquear'), ('mamaguevo', 'bloquear'), ('mamahuevo', 'bloquear'),
  ('malparido', 'bloquear'), ('malparida', 'bloquear'), ('gonorrea', 'bloquear'), ('huevon', 'revisar'), ('weon', 'revisar'), ('boludo', 'revisar'),
  ('pelotudo', 'bloquear'), ('pelotuda', 'bloquear'), ('forro', 'revisar'), ('concha de tu madre', 'bloquear'), ('conchatumadre', 'bloquear'),
  ('carajo', 'revisar'), ('joder', 'revisar'), ('jodido', 'revisar'), ('jodida', 'revisar'), ('polla', 'bloquear'), ('follar', 'bloquear'),
  ('cojones', 'bloquear'), ('tarado', 'revisar'), ('tarada', 'revisar'), ('basura', 'revisar'), ('escoria', 'bloquear'),
  ('muerete', 'bloquear'), ('matate', 'bloquear'), ('suicidate', 'bloquear'), ('te voy a matar', 'bloquear'), ('violar', 'bloquear'), ('violacion', 'revisar'),
  ('nazi', 'revisar'), ('negrata', 'bloquear'), ('sudaca', 'bloquear'), ('indio de mierda', 'bloquear'), ('cholo', 'revisar'), ('panchito', 'bloquear'),
  ('porno', 'bloquear'), ('pornografia', 'bloquear'), ('sexo', 'revisar'), ('desnuda', 'bloquear'), ('desnudo', 'revisar'), ('nudes', 'bloquear'),
  ('drogas', 'revisar'), ('cocaina', 'revisar'), ('estafa', 'revisar'), ('estafadores', 'revisar'), ('ladrones', 'revisar'), ('corruptos', 'revisar'),
  ('caralho', 'bloquear'), ('porra', 'revisar'), ('merda', 'bloquear'), ('foda-se', 'bloquear'), ('fodase', 'bloquear'), ('foder', 'bloquear'),
  ('filho da puta', 'bloquear'), ('fdp', 'bloquear'), ('viado', 'bloquear'), ('buceta', 'bloquear'), ('cuzao', 'bloquear'), ('otario', 'revisar'),
  ('vagabunda', 'bloquear'), ('arrombado', 'bloquear'), ('desgraçado', 'bloquear'), ('desgracado', 'bloquear'), ('babaca', 'revisar'),
  ('fuck', 'bloquear'), ('fucking', 'bloquear'), ('shit', 'bloquear'), ('bitch', 'bloquear'), ('bastard', 'bloquear'), ('asshole', 'bloquear'),
  ('dick', 'bloquear'), ('cunt', 'bloquear'), ('whore', 'bloquear'), ('slut', 'bloquear'), ('faggot', 'bloquear'), ('retard', 'bloquear'),
  ('nigger', 'bloquear'), ('nigga', 'bloquear'), ('kill yourself', 'bloquear'), ('kys', 'bloquear'), ('stupid', 'revisar'), ('idiot', 'revisar'),
  ('ctm', 'bloquear'), ('hdp', 'bloquear'), ('ptm', 'bloquear'), ('csm', 'bloquear'), ('mrd', 'bloquear'), ('qlo', 'bloquear'), ('ql', 'revisar')
on conflict (palabra) do nothing;
-- las palabras con tilde o ñ se guardan como las compara la moderación (sin tildes)
update public.palabras_bloqueadas set palabra = texto_normalizado(palabra) where palabra <> texto_normalizado(palabra)
  and not exists (select 1 from public.palabras_bloqueadas b where b.palabra = texto_normalizado(palabras_bloqueadas.palabra));

-- ---------- 7. Revisión con IA (workflow comunidad-moderar.yml, con la clave de servicio) ----------
create or replace function public.sistema_opiniones_sin_ia(p_limite int default 50)
returns table (id uuid, texto text, estado text) language sql stable security definer set search_path = public as $$
  select id, texto, estado from opiniones where ia_revisada = false and estado in ('publicada', 'revision') order by creada limit least(p_limite, 200)
$$;
create or replace function public.sistema_marcar_ia(p_id uuid, p_ok boolean, p_motivo text default null)
returns void language plpgsql security definer set search_path = public as $$
begin
  perform set_config('aurzane.sistema', '1', true);
  update opiniones set ia_revisada = true,
         estado = case when p_ok then estado else 'revision' end,
         motivo = case when p_ok then motivo else left('ia: ' || coalesce(p_motivo, 'contenido dudoso'), 200) end
   where id = p_id;
  perform set_config('aurzane.sistema', '', true);
end $$;
revoke all on function public.sistema_opiniones_sin_ia(int), public.sistema_marcar_ia(uuid, boolean, text) from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.sistema_opiniones_sin_ia(int), public.sistema_marcar_ia(uuid, boolean, text) to service_role;
  end if;
end $$;
