-- Step 1 of 2: list reports wrongly marked "duplicate". Changes nothing.
-- The old check called every report a duplicate of its nearest photo, anywhere in the city.
-- A real duplicate is within 150 m and its photo differs by at most 0.08, the limits in
-- ai-engine-service/app/repositories/media_repo.py.
-- No rows: nothing to repair, skip step 2.

with wrong as (
  select d.id, d.created_at, d.ai_confidence, d.jurisdiction_id, d.duplicate_of_issue_id,
         d.structured_data->>'title' as title, o.structured_data->>'title' as joined_to,
         round(st_distance(st_setsrid(st_point(d.longitude, d.latitude), 4326)::geography,
                           st_setsrid(st_point(o.longitude, o.latitude), 4326)::geography)) as metres_apart,
         (select min(a.embedding <=> b.embedding) from issue_media a, issue_media b
           where a.issue_id = d.id and b.issue_id = o.id) as photo_difference
  from issues d
  left join issues o on o.id = d.duplicate_of_issue_id and o.deleted_at is null
  where d.status = 'duplicate' and d.deleted_at is null
)
select id, title, joined_to, metres_apart, round(photo_difference::numeric, 3) as photo_difference, created_at
from wrong
where not coalesce(metres_apart <= 150 and photo_difference <= 0.08, false)
order by created_at;
