-- ============================================================
-- 010 — Correct two totals.
-- 1. v_business_impact_summary joined sponsorships, jobs, reviews and badges
--    in one query, so each released taka was counted once per review x badge
--    x job. Each figure now comes from its own subquery. Same columns.
-- 2. A badge without an expiry date could be stored again every night (NULLs
--    are distinct in a unique constraint). Keep the first of each.
-- Safe to run more than once.
-- ============================================================

create or replace view v_business_impact_summary as
select
  b.id as business_id,
  b.name,
  b.jurisdiction_id,
  coalesce(s.total, 0) as total_sponsorship_released,
  coalesce(s.issues, 0) as issues_sponsored,
  (select count(*) from marketplace_leads ml
     join marketplace_bids mb on mb.id = ml.assigned_bid_id
     where mb.business_id = b.id and mb.status = 'accepted' and ml.status = 'completed') as marketplace_jobs_completed,
  (select round(avg(r.rating)::numeric, 2) from business_reviews r where r.business_id = b.id) as avg_rating,
  (select count(*) from business_merits m
     where m.business_id = b.id and (m.expires_at is null or m.expires_at > now())) as active_merit_count
from businesses b
left join (
  select business_id, sum(amount) as total, count(distinct issue_id) as issues
  from sponsorships where status = 'released' group by business_id
) s on s.business_id = b.id;

delete from business_merits a using business_merits b
where a.business_id = b.business_id and a.merit_type = b.merit_type
  and a.expires_at is null and b.expires_at is null
  and (a.awarded_at, a.id) > (b.awarded_at, b.id);

create unique index if not exists uq_business_merits_no_expiry
  on business_merits (business_id, merit_type) where expires_at is null;
