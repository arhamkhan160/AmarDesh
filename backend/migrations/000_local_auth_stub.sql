-- ============================================================
-- 000 — LOCAL-ONLY STUB. Do not run against Supabase.
--
-- Supabase Auth already owns a real `auth.users` table. This file exists
-- solely so 001_shared.sql's `profiles.id references auth.users(id)` FK
-- has something to point at if you ever run this schema against plain
-- local Postgres instead of Supabase. The default docker-compose setup no
-- longer includes a local Postgres service, so this file isn't applied by
-- anything right now — it's kept for that fallback scenario only.
-- ============================================================
create extension if not exists "uuid-ossp";

create schema if not exists auth;
create table if not exists auth.users (
  id uuid primary key default uuid_generate_v4(),
  email text,
  created_at timestamptz not null default now()
);
