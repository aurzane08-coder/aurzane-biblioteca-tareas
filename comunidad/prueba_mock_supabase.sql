create schema if not exists extensions;
create schema if not exists auth;
do $$ begin create role anon nologin; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated nologin; exception when duplicate_object then null; end $$;
grant usage on schema public, auth, extensions to anon, authenticated;
create table auth.users (id uuid primary key, email text);
create or replace function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
create or replace function auth.email() returns text language sql stable as $$ select nullif(current_setting('request.jwt.claim.email', true), '') $$;
create table public.administradores (user_id uuid primary key);
create or replace function public.es_admin() returns boolean language sql stable security definer set search_path = public as $$ select exists (select 1 from administradores where user_id = auth.uid()) $$;
grant execute on function public.es_admin() to anon, authenticated;
insert into auth.users values ('00000000-0000-0000-0000-0000000000a1','ana@x.com'),('00000000-0000-0000-0000-0000000000b2','beto@x.com'),
 ('00000000-0000-0000-0000-0000000000c3','caro@x.com'),('00000000-0000-0000-0000-0000000000d4','dani@x.com'),('00000000-0000-0000-0000-0000000000ad','admin@x.com');
insert into public.administradores values ('00000000-0000-0000-0000-0000000000ad');
do $$ begin create role service_role nologin bypassrls; exception when duplicate_object then null; end $$;
grant usage on schema public to service_role;
