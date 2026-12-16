-- ============================================================
-- 008 — Lock Supabase's Data API out of the public schema.
-- Supabase serves every public table/view through PostgREST to its
-- `anon` and `authenticated` roles (the anon key is public). AmarDesh
-- never uses that API: the services connect as `postgres`, the tables'
-- owner, which RLS and these revokes don't affect.
-- Skips itself where those roles don't exist (plain Postgres, e.g. the
-- local db image), so it is safe to run everywhere.
-- ============================================================
do $$
declare t record;
begin
  if not exists (select 1 from pg_roles where rolname = 'anon')
     or not exists (select 1 from pg_roles where rolname = 'authenticated') then
    raise notice '008: no anon/authenticated roles, nothing to lock down';
    return;
  end if;

  -- No policies = anon/authenticated see and change nothing.
  -- Own tables only: PostGIS's spatial_ref_sys belongs to supabase_admin
  -- (public reference data; altering it fails with "must be owner").
  for t in select tablename from pg_tables where schemaname = 'public' and tableowner = current_user loop
    execute format('alter table public.%I enable row level security', t.tablename);
  end loop;

  -- RLS doesn't cover views (the analytics views run as their owner),
  -- so also take the API roles' rights away on everything in public.
  revoke all on all tables    in schema public from anon, authenticated;
  revoke all on all sequences in schema public from anon, authenticated;
  revoke all on all functions in schema public from anon, authenticated;

  -- And on anything created later, whoever (postgres) creates it.
  alter default privileges in schema public revoke all on tables    from anon, authenticated;
  alter default privileges in schema public revoke all on sequences from anon, authenticated;
  alter default privileges in schema public revoke all on functions from anon, authenticated;
end $$;
