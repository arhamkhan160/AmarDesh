-- ============================================================
-- 002 — issues-service (spec §4.2, seed data §5)
-- ============================================================

create table issue_categories (
  id uuid primary key default uuid_generate_v4(),
  name text not null,
  slug text not null unique,
  icon text,
  form_schema jsonb not null,
  is_marketplace_eligible boolean not null default false,
  display_order integer not null default 0,
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

create type issue_status as enum (
  'submitted', 'ai_processing', 'pending_review', 'verified', 'assigned',
  'in_progress', 'resolved', 'reopened', 'rejected', 'duplicate'
);

create table issues (
  id uuid primary key default uuid_generate_v4(),
  reporter_id uuid not null references profiles(id),
  jurisdiction_id uuid references jurisdictions(id),
  category_id uuid not null references issue_categories(id),
  structured_data jsonb not null default '{}',
  description text,
  severity_score numeric(4,3),
  ai_confidence numeric(4,3),
  status issue_status not null default 'submitted',
  latitude double precision not null,
  longitude double precision not null,
  address text,
  assigned_authority_id uuid references profiles(id),
  duplicate_of_issue_id uuid references issues(id),
  is_anonymous boolean not null default false,
  sla_due_at timestamptz,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index idx_issues_status on issues(status);
create index idx_issues_jurisdiction on issues(jurisdiction_id);
create index idx_issues_category on issues(category_id);
create index idx_issues_reporter on issues(reporter_id);
create index idx_issues_sla on issues(sla_due_at) where status in ('verified', 'assigned', 'in_progress');

create trigger trg_issues_updated_at
  before update on issues
  for each row execute function set_updated_at();

-- ── Media + AI analysis artifacts (media_url is produced by §5.1's
-- imgbb upload proxy, POST /media/upload — never a client-supplied link) ──
create table issue_media (
  id uuid primary key default uuid_generate_v4(),
  issue_id uuid not null references issues(id) on delete cascade,
  media_url text not null,
  thumb_url text,
  media_delete_url text,           -- imgbb delete_url, kept for future cleanup tooling
  media_type text not null default 'image',
  phash text,
  embedding vector(128),
  fraud_score numeric(4,3),
  fraud_flags jsonb,
  exif_meta jsonb,
  created_at timestamptz not null default now()
);

create index idx_issue_media_embedding on issue_media using ivfflat (embedding vector_cosine_ops);
create index idx_issue_media_issue on issue_media(issue_id);

create table issue_status_history (
  id uuid primary key default uuid_generate_v4(),
  issue_id uuid not null references issues(id) on delete cascade,
  from_status issue_status,
  to_status issue_status not null,
  changed_by uuid references profiles(id),
  note text,
  created_at timestamptz not null default now()
);

create index idx_issue_status_history_issue on issue_status_history(issue_id);

create table issue_votes (
  id uuid primary key default uuid_generate_v4(),
  issue_id uuid not null references issues(id) on delete cascade,
  user_id uuid not null references profiles(id),
  vote_type text not null check (vote_type in ('up', 'down')),
  created_at timestamptz not null default now(),
  unique (issue_id, user_id)
);

-- 'no_jurisdiction_match' added per §6 step 4 — a distinct reason rather
-- than repurposing 'flagged_by_user' for an unrelated case.
create type review_reason as enum ('low_confidence', 'category_mismatch', 'flagged_by_user', 'no_jurisdiction_match');
create type review_status as enum ('pending', 'approved', 'rejected', 'recategorized');

create table issue_review_queue (
  id uuid primary key default uuid_generate_v4(),
  issue_id uuid not null references issues(id) on delete cascade,
  reason review_reason not null,
  ai_confidence numeric(4,3),
  ai_suggested_category_id uuid references issue_categories(id),
  status review_status not null default 'pending',
  reviewed_by uuid references profiles(id),
  reviewed_at timestamptz,
  created_at timestamptz not null default now()
);

create index idx_review_queue_status on issue_review_queue(status);

create type dispute_status as enum ('open', 'upheld', 'dismissed');

create table issue_disputes (
  id uuid primary key default uuid_generate_v4(),
  issue_id uuid not null references issues(id) on delete cascade,
  raised_by uuid not null references profiles(id),
  reason text not null,
  status dispute_status not null default 'open',
  resolved_by uuid references profiles(id),
  resolved_at timestamptz,
  created_at timestamptz not null default now()
);

create table issue_follow_ups (
  id uuid primary key default uuid_generate_v4(),
  issue_id uuid not null references issues(id) on delete cascade,
  media_url text,
  note text,
  created_by uuid not null references profiles(id),
  created_at timestamptz not null default now()
);

-- ── Seed: nine categories, each with its own form (§5) ──────────────
insert into issue_categories (name, slug, icon, is_marketplace_eligible, display_order, form_schema) values

('Pothole', 'pothole', 'pothole', false, 1, '{
  "fields": [
    {"key": "road_type", "label": "Road type", "type": "select", "required": true,
     "options": ["Main road", "Residential street", "Highway", "Alley"]},
    {"key": "estimated_size", "label": "Estimated size", "type": "select", "required": true,
     "options": ["Small (under 1 ft)", "Medium (1-3 ft)", "Large (over 3 ft)"]},
    {"key": "traffic_impact", "label": "Traffic impact", "type": "select", "required": true,
     "options": ["No impact", "Slows traffic", "Blocks one lane", "Blocks the road"]}
  ]
}'),

('Garbage', 'garbage', 'garbage', true, 2, '{
  "fields": [
    {"key": "waste_type", "label": "Type of waste", "type": "select", "required": true,
     "options": ["Household waste", "Construction debris", "Medical waste", "Industrial waste"]},
    {"key": "accumulation_duration", "label": "How long has this been there?", "type": "select", "required": true,
     "options": ["Just noticed", "A few days", "Over a week", "Ongoing / recurring"]},
    {"key": "is_recurring", "label": "Has this happened before at this spot?", "type": "boolean", "required": true}
  ]
}'),

('Streetlight', 'streetlight', 'streetlight', true, 3, '{
  "fields": [
    {"key": "fault_type", "label": "What is wrong?", "type": "select", "required": true,
     "options": ["Not working at all", "Flickering", "Damaged pole/fixture", "On during daytime"]},
    {"key": "area_darkness_risk", "label": "Safety impact", "type": "select", "required": true,
     "options": ["Low - other lights nearby", "Medium", "High - only light on this stretch"]}
  ]
}'),

('Water Leak', 'water_leak', 'water_leak', true, 4, '{
  "fields": [
    {"key": "leak_type", "label": "Leak source", "type": "select", "required": true,
     "options": ["Broken pipe", "Manhole overflow", "Water main", "Unknown"]},
    {"key": "water_wastage_estimate", "label": "Estimated water loss", "type": "select", "required": true,
     "options": ["Slow drip", "Steady flow", "Heavy flow / flooding"]}
  ]
}'),

('Drainage / Waterlogging', 'drainage_waterlogging', 'drainage', true, 5, '{
  "fields": [
    {"key": "water_depth", "label": "Water depth", "type": "select", "required": true,
     "options": ["Ankle-deep", "Knee-deep", "Waist-deep or higher"]},
    {"key": "blocks_access", "label": "Does this block road access?", "type": "boolean", "required": true},
    {"key": "duration", "label": "How long has it been waterlogged?", "type": "select", "required": true,
     "options": ["Since last rain", "Several days", "Persistent / doesn''t drain"]}
  ]
}'),

('Graffiti', 'graffiti', 'graffiti', false, 6, '{
  "fields": [
    {"key": "surface_type", "label": "Surface", "type": "select", "required": true,
     "options": ["Public wall", "Government building", "Private property", "Bridge/underpass"]},
    {"key": "content_type", "label": "Content", "type": "select", "required": false,
     "options": ["Tagging/vandalism", "Political", "Offensive content", "Other"]}
  ]
}'),

('Illegal Parking', 'illegal_parking', 'parking', false, 7, '{
  "fields": [
    {"key": "vehicle_type", "label": "Vehicle type", "type": "select", "required": true,
     "options": ["Car", "Truck/lorry", "Rickshaw/CNG", "Bus"]},
    {"key": "obstruction_type", "label": "What does it block?", "type": "select", "required": true,
     "options": ["Footpath", "Traffic lane", "Emergency access", "Driveway/entrance"]}
  ]
}'),

('Traffic Signal', 'traffic_signal', 'traffic_signal', true, 8, '{
  "fields": [
    {"key": "fault_type", "label": "What is wrong?", "type": "select", "required": true,
     "options": ["Not working", "Stuck on one color", "Timing seems wrong", "Physically damaged"]},
    {"key": "intersection_risk", "label": "Intersection risk level", "type": "select", "required": true,
     "options": ["Low - low traffic", "Medium", "High - busy intersection"]}
  ]
}'),

('Other', 'other', 'other', false, 9, '{
  "fields": [
    {"key": "free_text_category", "label": "Briefly describe the type of issue", "type": "text", "required": true}
  ]
}');
