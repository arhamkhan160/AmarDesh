-- ============================================================
-- 999 — LOCAL DEV / DEMO SEED ONLY.
-- Not part of the spec's schema — a couple of rows so the API is
-- exercisable immediately after `docker compose up` without hand-rolling
-- test data first. Do not run this against a real Supabase project.
-- ============================================================

insert into jurisdictions (id, name, type, centroid_lat, centroid_lng, fallback_radius_km)
values ('00000000-0000-0000-0000-000000000002', 'Demo City Corporation', 'city_corporation', 23.8103, 90.4125, 25.0);

insert into jurisdictions (id, name, type, parent_id, centroid_lat, centroid_lng, fallback_radius_km)
values ('00000000-0000-0000-0000-000000000001', 'Demo Ward 1', 'ward',
        '00000000-0000-0000-0000-000000000002', 23.8103, 90.4125, 5.0);

-- A demo citizen, authority (scoped to Demo Ward 1), and admin. Passwords/JWTs
-- are out of scope here — these rows exist so FKs from issues/profiles have
-- something valid to point at; issue real Supabase Auth users in prod.
insert into auth.users (id, email) values
  ('10000000-0000-0000-0000-000000000001', 'citizen.demo@yourbd.ai'),
  ('10000000-0000-0000-0000-000000000002', 'authority.demo@yourbd.ai'),
  ('10000000-0000-0000-0000-000000000003', 'admin.demo@yourbd.ai');

insert into profiles (id, full_name, role, jurisdiction_id) values
  ('10000000-0000-0000-0000-000000000001', 'Demo Citizen', 'citizen', null),
  ('10000000-0000-0000-0000-000000000002', 'Demo Authority', 'authority', '00000000-0000-0000-0000-000000000001'),
  ('10000000-0000-0000-0000-000000000003', 'Demo Admin', 'admin', null);
