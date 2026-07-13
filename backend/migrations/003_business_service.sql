-- ============================================================
-- 003 — business-service (spec §4.3)
-- ============================================================

create type business_verification_status as enum ('pending', 'verified', 'rejected', 'suspended');
create type business_tier as enum ('free', 'growth', 'enterprise');

create table businesses (
  id uuid primary key default uuid_generate_v4(),
  owner_id uuid not null references profiles(id),
  name text not null,
  category text,
  description text,
  logo_url text,
  verification_status business_verification_status not null default 'pending',
  tier business_tier not null default 'free',
  jurisdiction_id uuid references jurisdictions(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index idx_businesses_jurisdiction on businesses(jurisdiction_id);
create index idx_businesses_verification on businesses(verification_status);
create index idx_businesses_owner on businesses(owner_id);

create trigger trg_businesses_updated_at
  before update on businesses
  for each row execute function set_updated_at();

create table business_documents (
  id uuid primary key default uuid_generate_v4(),
  business_id uuid not null references businesses(id) on delete cascade,
  document_type text not null,
  file_url text not null,
  uploaded_at timestamptz not null default now(),
  verified_by uuid references profiles(id),
  verified_at timestamptz
);

create type sponsorship_status as enum (
  'pledged', 'escrowed', 'work_verified', 'released', 'disputed', 'refunded'
);

create table sponsorships (
  id uuid primary key default uuid_generate_v4(),
  business_id uuid not null references businesses(id),
  issue_id uuid not null references issues(id),
  amount numeric(10,2) not null,
  status sponsorship_status not null default 'pledged',
  payment_gateway text,
  payment_reference text,
  proof_media_url text,
  disbursement_reference text,
  verified_by uuid references profiles(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index idx_sponsorships_status on sponsorships(status);
create index idx_sponsorships_business on sponsorships(business_id);
create index idx_sponsorships_issue on sponsorships(issue_id);

create trigger trg_sponsorships_updated_at
  before update on sponsorships
  for each row execute function set_updated_at();

create type lead_status as enum ('open', 'bidding_closed', 'assigned', 'in_progress', 'completed', 'cancelled');
create type bid_status as enum ('submitted', 'accepted', 'rejected', 'withdrawn');
create type commission_payment_status as enum ('pending', 'paid', 'waived');

create table marketplace_leads (
  id uuid primary key default uuid_generate_v4(),
  issue_id uuid not null references issues(id),
  status lead_status not null default 'open',
  commission_rate numeric(4,3) not null default 0.10,
  assigned_bid_id uuid,
  bidding_closes_at timestamptz not null default (now() + interval '5 days'),
  assigned_at timestamptz,          -- set when a bid is selected; backs §9.5's fast_responder metric
  created_at timestamptz not null default now()
);

create table marketplace_bids (
  id uuid primary key default uuid_generate_v4(),
  lead_id uuid not null references marketplace_leads(id) on delete cascade,
  business_id uuid not null references businesses(id),
  proposed_amount numeric(10,2) not null,
  eta_days integer not null,
  message text,
  status bid_status not null default 'submitted',
  created_at timestamptz not null default now()
);

alter table marketplace_leads
  add constraint fk_marketplace_leads_assigned_bid
  foreign key (assigned_bid_id) references marketplace_bids(id);

create index idx_marketplace_bids_lead on marketplace_bids(lead_id);
create index idx_marketplace_leads_status on marketplace_leads(status);

create table marketplace_commissions (
  id uuid primary key default uuid_generate_v4(),
  lead_id uuid not null references marketplace_leads(id),
  business_id uuid not null references businesses(id),
  commission_amount numeric(10,2) not null,
  payment_status commission_payment_status not null default 'pending',
  payment_reference text,
  paid_at timestamptz,
  created_at timestamptz not null default now()
);

create type campaign_status as enum ('draft', 'active', 'paused', 'completed');

create table ad_campaigns (
  id uuid primary key default uuid_generate_v4(),
  business_id uuid not null references businesses(id),
  title text not null,
  creative_text text,
  creative_media_url text,
  target_jurisdiction_id uuid references jurisdictions(id),
  budget_per_day numeric(10,2) not null,
  spent_total numeric(10,2) not null default 0,
  status campaign_status not null default 'draft',
  starts_at timestamptz,
  ends_at timestamptz,
  created_at timestamptz not null default now()
);

create table ad_impressions (
  id uuid primary key default uuid_generate_v4(),
  campaign_id uuid not null references ad_campaigns(id) on delete cascade,
  user_id uuid references profiles(id),
  shown_at timestamptz not null default now(),
  clicked boolean not null default false
);

create index idx_ad_impressions_campaign on ad_impressions(campaign_id);
create index idx_ad_campaigns_status on ad_campaigns(status);

create table business_reviews (
  id uuid primary key default uuid_generate_v4(),
  business_id uuid not null references businesses(id),
  citizen_id uuid not null references profiles(id),
  related_sponsorship_id uuid references sponsorships(id),
  related_lead_id uuid references marketplace_leads(id),
  rating integer not null check (rating between 1 and 5),
  comment text,
  created_at timestamptz not null default now(),
  unique (business_id, citizen_id, related_sponsorship_id, related_lead_id)
);

create type merit_type as enum (
  'verified', 'top_sponsor', 'fast_responder', 'community_choice', 'area_champion', 'eco_friendly'
);

create table business_merits (
  id uuid primary key default uuid_generate_v4(),
  business_id uuid not null references businesses(id),
  merit_type merit_type not null,
  awarded_at timestamptz not null default now(),
  expires_at timestamptz,
  metadata jsonb,
  unique (business_id, merit_type, expires_at)
);

create index idx_business_merits_business on business_merits(business_id);
