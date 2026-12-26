-- Step 2 of 2: send the reports listed by repair_duplicates_1_list.sql to the review queue,
-- where the ward office verifies or rejects each one. Real duplicates stay as they are.
-- Reports with no ward go to the queue too; only admins see those.
-- One statement, so it all happens or none of it does. A second run finds nothing.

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
), moved as (
  update issues i set status = 'pending_review', duplicate_of_issue_id = null
  from wrong w
  where i.id = w.id and i.status = 'duplicate'
    and not coalesce(metres_apart <= 150 and photo_difference <= 0.08, false)
  returning i.id, i.ai_confidence, i.jurisdiction_id
), queued as (
  insert into issue_review_queue (issue_id, reason, ai_confidence)
  select id, (case when jurisdiction_id is null then 'no_jurisdiction_match' else 'low_confidence' end)::review_reason, ai_confidence
  from moved
), logged as (
  insert into issue_status_history (issue_id, from_status, to_status, note)
  select id, 'duplicate', 'pending_review', 'It was joined to another case by mistake.'
  from moved
)
select count(*) as reports_sent_to_review from moved;
