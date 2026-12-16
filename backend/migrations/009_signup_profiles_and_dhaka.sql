-- ============================================================
-- 009 — Sign-up profiles + a Dhaka jurisdiction.
-- 1. Every new Supabase Auth user gets a citizen profile, so the services
--    (which read role/tier from `profiles`) accept them straight away.
--    Admins promote someone by updating profiles.role (and, for an
--    authority, profiles.jurisdiction_id).
--    Supabase only: skipped where `supabase_auth_admin` doesn't exist
--    (local/CI image, whose seed inserts users and profiles itself).
-- 2. One Dhaka city-corporation jurisdiction with a radius fallback, so
--    reports anywhere in Dhaka get an office until ward boundaries exist.
-- ============================================================

create or replace function public.create_profile_for_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, full_name)
  values (new.id, nullif(trim(new.raw_user_meta_data ->> 'full_name'), ''))
  on conflict (id) do nothing;
  return new;
end;
$$;

do $$
begin
  if exists (select 1 from pg_roles where rolname = 'supabase_auth_admin') then
    drop trigger if exists trg_create_profile_for_new_user on auth.users;
    create trigger trg_create_profile_for_new_user
      after insert on auth.users
      for each row execute function public.create_profile_for_new_user();
  else
    raise notice '009: not Supabase, no sign-up trigger';
  end if;
end $$;

-- Not callable through the API (008 revokes defaults; be explicit for this one).
revoke all on function public.create_profile_for_new_user() from public;

insert into jurisdictions (name, type, centroid_lat, centroid_lng, fallback_radius_km)
select 'Dhaka', 'city_corporation', 23.8103, 90.4125, 35.0
where not exists (select 1 from jurisdictions where name = 'Dhaka');
