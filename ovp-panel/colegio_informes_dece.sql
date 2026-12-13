-- 13/12/2026 · El DECE (rol «orientador» del colegio) ve y descarga el informe de cada estudiante de su colegio
-- sin que el estudiante tenga que compartirlo: es quien lo revisa y lo firma. Dirección sigue viéndolo solo si
-- el estudiante lo comparte. Cada apertura queda registrada (quién, cuándo, qué estudiante).

create table if not exists public.colegio_informe_accesos (
  id bigint generated always as identity primary key,
  membrete_id uuid not null,
  cliente_id uuid not null,
  email text not null,
  motivo text not null default 'ver' check (motivo in ('ver','excel','zip')),
  creado timestamptz not null default now()
);
alter table public.colegio_informe_accesos enable row level security;
drop policy if exists "solo admin" on public.colegio_informe_accesos;
create policy "solo admin" on public.colegio_informe_accesos for select using (public.es_admin());
create index if not exists colegio_informe_accesos_cli on public.colegio_informe_accesos (cliente_id, creado desc);

create or replace function public.es_orientador_colegio(p uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from colegio_miembros where membrete_id = p and email = lower(auth.email()) and rol = 'orientador')
$$;

drop function if exists public.colegio_informe(uuid);
create or replace function public.colegio_informe(p_cliente uuid, p_motivo text default 'ver') returns jsonb
language plpgsql volatile security definer set search_path = public as $$
declare c clientes%rowtype;
begin
  select * into c from clientes where id = p_cliente and eliminado_at is null;
  if not found then return null; end if;
  if not (public.es_admin()
          or public.es_orientador_colegio(c.membrete_id)
          or (c.comparte_informe_colegio and public.es_miembro_colegio(c.membrete_id))) then
    raise exception 'sin permiso';
  end if;
  if not public.es_admin() then
    insert into colegio_informe_accesos (membrete_id, cliente_id, email, motivo)
    values (c.membrete_id, c.id, lower(auth.email()), case when p_motivo in ('ver','excel','zip') then p_motivo else 'ver' end);
  end if;
  return jsonb_build_object(
    'cliente', jsonb_build_object('id', c.id, 'nombre', c.nombre, 'edad', c.edad, 'sexo', c.sexo, 'curso', c.curso, 'institucion', c.institucion,
       'grupo_normativo', c.grupo_normativo, 'membrete_id', c.membrete_id, 'profesional_id', c.profesional_id, 'plan', c.plan,
       'activaciones', (select coalesce(jsonb_agg(to_jsonb(a)), '[]'::jsonb) from activaciones a where a.cliente_id = c.id)),
    'chaside', (select coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb) from respuestas_chaside x where x.cliente_id = c.id),
    'holland', (select coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb) from respuestas_holland x where x.cliente_id = c.id),
    'af5', (select coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb) from respuestas_af5 x where x.cliente_id = c.id),
    'chte', (select coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb) from respuestas_chte x where x.cliente_id = c.id),
    'apt_b', (select coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb) from respuestas_apt_b x where x.cliente_id = c.id),
    'apt_a', (select coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb) from respuestas_apt_a x where x.cliente_id = c.id));
end $$;

revoke execute on function public.colegio_informe(uuid, text), public.es_orientador_colegio(uuid) from public, anon;
grant execute on function public.colegio_informe(uuid, text), public.es_orientador_colegio(uuid) to authenticated;
