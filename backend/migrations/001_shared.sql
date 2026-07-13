-- ============================================================
-- 001 — Shared / Identity & Jurisdiction (spec §4.1)
-- ============================================================
create extension if not exists "uuid-ossp";
create extension if not exists vector;
create extension if not exists postgis;

-- ── Jurisdictions (owned by issues-service) ─────────────────────────
create type jurisdiction_type as enum ('ward', 'city_corporation', 'district', 'division', 'national');

create table jurisdictions (
  id uuid primary key default uuid_generate_v4(),
  name text not null,
  type jurisdiction_type not null,
  parent_id uuid references jurisdictions(id),
  boundary geometry(Polygon, 4326),
  centroid_lat double precision,
  centroid_lng double precision,
  fallback_radius_km numeric(5,2),
  created_at timestamptz not null default now()
);

create index idx_jurisdictions_boundary on jurisdictions using gist (boundary);
create index idx_jurisdictions_parent on jurisdictions(parent_id);

-- ── Profiles (extends auth.users) ───────────────────────────────────
-- `auth.users` is Supabase Auth's own table — it already exists on the
-- target project, this migration only ever reads it via FK. (Running
-- entirely without Supabase — e.g. plain local Postgres — needs
-- 000_local_auth_stub.sql applied first; not needed against Supabase.)

create type user_role as enum ('citizen', 'authority', 'business', 'admin');
create type citizen_tier as enum ('bronze', 'silver', 'gold', 'platinum');

create table profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  phone text,
  phone_verified boolean not null default false,
  role user_role not null default 'citizen',
  jurisdiction_id uuid references jurisdictions(id),
  trust_score numeric(4,2) not null default 1.00,
  points_balance integer not null default 0,
  lifetime_points integer not null default 0,
  citizen_tier citizen_tier not null default 'bronze',
  preferred_language text not null default 'bn',
  anonymous_mode_enabled boolean not null default false,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index idx_profiles_role on profiles(role);
create index idx_profiles_jurisdiction on profiles(jurisdiction_id);

-- Authority accounts must have a jurisdiction — enforced at the DB level
-- (§4.1) since this is the exact rule whose absence was the original bug.
create or replace function enforce_authority_jurisdiction()
returns trigger as $$
begin
  if new.role = 'authority' and new.jurisdiction_id is null then
    raise exception 'authority profiles must have a jurisdiction_id';
  end if;
  return new;
end;
$$ language plpgsql;

create trigger trg_enforce_authority_jurisdiction
  before insert or update on profiles
  for each row execute function enforce_authority_jurisdiction();

-- Generic updated_at trigger reused by every table below that has the column.
create or replace function set_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

create trigger trg_profiles_updated_at
  before update on profiles
  for each row execute function set_updated_at();
