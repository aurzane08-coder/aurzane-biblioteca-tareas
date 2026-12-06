-- Colegios, sexta parte (06/12/2026). Re-ejecutable.
-- Eliminar un colegio desde el admin: fallaba si tenía estudiantes ya eliminados (siguen en clientes con eliminado_at y la
-- clave ajena impedía borrar). Ahora: solo administración, se niega si tiene estudiantes activos, desvincula los ya
-- eliminados y borra el colegio (sus accesos, bloqueos y cambios se van con él; el admin guarda antes una copia en el servidor).
create or replace function public.colegio_eliminar(p_membrete uuid) returns jsonb
language plpgsql security definer set search_path = public as $$
declare n_activos int; n_desv int;
begin
  if not public.es_admin() then raise exception 'sin permiso'; end if;
  select count(*) into n_activos from clientes where membrete_id = p_membrete and eliminado_at is null;
  if n_activos > 0 then raise exception 'Tiene % estudiantes activos. Usa «Dar de baja» para no perder sus informes.', n_activos; end if;
  update clientes set membrete_id = null where membrete_id = p_membrete and eliminado_at is not null;
  get diagnostics n_desv = row_count;
  delete from membretes where id = p_membrete;
  if not found then raise exception 'No encuentro ese colegio.'; end if;
  return jsonb_build_object('eliminado', true, 'desvinculados', n_desv);
end $$;
revoke execute on function public.colegio_eliminar(uuid) from public, anon;
grant execute on function public.colegio_eliminar(uuid) to authenticated;
