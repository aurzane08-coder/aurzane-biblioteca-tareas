-- Colegios, séptima parte (06/12/2026). Re-ejecutable.
-- «Eliminar colegio» seguía fallando con clientes_membrete_id_fkey: dentro de colegio_eliminar las políticas de seguridad
-- de clientes ocultaban las filas de estudiantes ya eliminados, así que no se desvinculaban. Ahora la clave ajena desvincula
-- sola (on delete set null): al borrar un colegio, sus estudiantes eliminados quedan sin colegio. Los estudiantes activos
-- siguen protegidos: el admin comprueba antes con colegio_estudiantes y pide «Dar de baja» en vez de eliminar.
alter table public.clientes drop constraint if exists clientes_membrete_id_fkey;
alter table public.clientes add constraint clientes_membrete_id_fkey
  foreign key (membrete_id) references public.membretes(id) on delete set null;
