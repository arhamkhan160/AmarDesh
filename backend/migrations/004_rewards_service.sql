-- ============================================================
-- 004 — rewards-service (spec §4.4, seed data §10.2/10.4)
-- ============================================================

create table reward_rules (
  id uuid primary key default uuid_generate_v4(),
  action_code text not null unique,
  points integer not null,
  description text,
  is_active boolean not null default true,
  updated_at timestamptz not null default now()
);

create table rewards_ledger (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references profiles(id),
  action_code text not null references reward_rules(action_code),
  points_delta integer not null,
  related_entity_type text,
  related_entity_id uuid,
  created_at timestamptz not null default now()
);

create index idx_rewards_ledger_user on rewards_ledger(user_id);

create table trust_score_events (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references profiles(id),
  delta numeric(4,2) not null,
  reason_code text not null,
  related_issue_id uuid references issues(id),
  created_at timestamptz not null default now()
);

create index idx_trust_score_events_user on trust_score_events(user_id);

create table citizen_tier_thresholds (
  tier citizen_tier primary key,
  min_lifetime_points integer not null,
  perks jsonb not null
);

create table reward_catalog (
  id uuid primary key default uuid_generate_v4(),
  business_id uuid references businesses(id),
  title text not null,
  description text,
  points_cost integer not null,
  stock_remaining integer,
  jurisdiction_scope_id uuid references jurisdictions(id),
  valid_until timestamptz,
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

create type redemption_status as enum ('reserved', 'fulfilled', 'expired', 'cancelled');

create table reward_redemptions (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references profiles(id),
  catalog_item_id uuid not null references reward_catalog(id),
  points_spent integer not null,
  redemption_code text not null unique,
  status redemption_status not null default 'reserved',
  created_at timestamptz not null default now()
);

create type leaderboard_period as enum ('weekly', 'monthly', 'all_time');
create type leaderboard_subject as enum ('citizen', 'business');

create table leaderboard_snapshots (
  id uuid primary key default uuid_generate_v4(),
  jurisdiction_id uuid not null references jurisdictions(id),
  period_type leaderboard_period not null,
  period_start date not null,
  subject_type leaderboard_subject not null,
  subject_id uuid not null,
  rank integer not null,
  score numeric(10,2) not null,
  score_breakdown jsonb,
  computed_at timestamptz not null default now(),
  unique (jurisdiction_id, period_type, period_start, subject_type, subject_id)
);

create index idx_leaderboard_lookup
  on leaderboard_snapshots(jurisdiction_id, period_type, subject_type, rank);

-- ── Seed: point rules (§10.2) ────────────────────────────────────────
insert into reward_rules (action_code, points, description) values
  ('report_submitted', 5, 'On clearing the content-validity gate (auto or reviewed)'),
  ('report_verified', 10, 'On transition to verified'),
  ('report_resolved', 20, 'On transition to resolved, once per issue'),
  ('report_upvoted', 1, 'Per unique upvoter on the citizen''s report, capped at +20 per issue'),
  ('vote_cast', 1, 'For casting a vote on someone else''s report, capped at 10/day'),
  ('first_report_in_category', 5, 'One-time per citizen per category'),
  ('phone_verified', 15, 'One-time'),
  ('referral_converted', 25, 'Referred citizen must reach their own first report_verified'),
  ('report_rejected', -15, 'On transition to rejected via the review queue'),
  ('report_duplicate', 0, 'Neutral - a good-faith duplicate is not penalized');

-- ── Seed: citizen tier thresholds (§10.4) ────────────────────────────
insert into citizen_tier_thresholds (tier, min_lifetime_points, perks) values
  ('bronze', 0, '{"description": "Base experience"}'),
  ('silver', 100, '{"description": "Anonymous reporting mode unlocked"}'),
  ('gold', 500, '{"description": "Silver perks + skip low-confidence review queue when trust_score >= 2.0 + Gold-only catalog items"}'),
  ('platinum', 2000, '{"description": "Gold perks + featured leaderboard profile + early access to new features"}');
