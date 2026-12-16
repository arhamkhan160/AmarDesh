-- ============================================================
-- 006 — analytics-service views (spec §4.6)
-- ============================================================

create view v_area_kpis as
select
  j.id as jurisdiction_id,
  j.name as jurisdiction_name,
  count(i.id) filter (where i.status not in ('resolved', 'rejected', 'duplicate')) as open_issues,
  count(i.id) filter (where i.status = 'resolved' and i.updated_at > now() - interval '30 days') as resolved_last_30d,
  avg(extract(epoch from (i.updated_at - i.created_at)) / 3600)
    filter (where i.status = 'resolved') as avg_resolution_hours
from jurisdictions j
left join issues i on i.jurisdiction_id = j.id
group by j.id, j.name;

create view v_business_impact_summary as
select
  b.id as business_id,
  b.name,
  b.jurisdiction_id,
  coalesce(sum(s.amount) filter (where s.status = 'released'), 0) as total_sponsorship_released,
  count(distinct s.issue_id) filter (where s.status = 'released') as issues_sponsored,
  count(distinct ml.id) filter (where ml.status = 'completed') as marketplace_jobs_completed,
  round(avg(r.rating)::numeric, 2) as avg_rating,
  count(distinct m.id) as active_merit_count
from businesses b
left join sponsorships s on s.business_id = b.id
left join marketplace_bids mb on mb.business_id = b.id and mb.status = 'accepted'
left join marketplace_leads ml on ml.assigned_bid_id = mb.id
left join business_reviews r on r.business_id = b.id
left join business_merits m on m.business_id = b.id and (m.expires_at is null or m.expires_at > now())
group by b.id, b.name, b.jurisdiction_id;
