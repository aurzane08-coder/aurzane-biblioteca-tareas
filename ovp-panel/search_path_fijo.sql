-- 13/12/2026 · Supabase Security Advisor («Function Search Path Mutable»): fija search_path en todas las funciones
-- propias del esquema public que no lo tienen (evita que alguien cambie el search_path para suplantar tablas).
do $$
declare f record; n int := 0;
begin
  for f in
    select p.oid::regprocedure as firma
      from pg_proc p join pg_namespace s on s.oid = p.pronamespace
     where s.nspname = 'public' and p.prokind in ('f','p')
       and not exists (select 1 from pg_depend d where d.objid = p.oid and d.deptype = 'e')   -- no tocar funciones de extensiones
       and (p.proconfig is null or not exists (select 1 from unnest(p.proconfig) c where c like 'search_path=%'))
  loop
    execute format('alter function %s set search_path = public, extensions', f.firma);
    n := n + 1;
  end loop;
  raise notice 'funciones con search_path fijado: %', n;
end $$;
select count(*) as sin_search_path from pg_proc p join pg_namespace s on s.oid = p.pronamespace
 where s.nspname = 'public' and (p.proconfig is null or not exists (select 1 from unnest(p.proconfig) c where c like 'search_path=%'))
   and not exists (select 1 from pg_depend d where d.objid = p.oid and d.deptype = 'e');
