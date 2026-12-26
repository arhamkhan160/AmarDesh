-- ============================================================
-- Dhaka demo issues: 600 reports spread over 34 real neighbourhoods,
-- for testing the map, filters, groups and ward-office queue.
-- Not a migration: run it by hand, once, against a dev/demo database.
--
-- Every row carries structured_data.seed = 'dhaka-demo'. To undo:
--   delete from issues where structured_data->>'seed' = 'dhaka-demo';
-- Re-running first deletes the previous demo rows, so it never doubles up.
--
-- Needs: at least one citizen profile (reporter), the 'Dhaka' jurisdiction
-- (migration 009) and the nine categories (migration 002).
-- ============================================================

begin;

delete from issues where structured_data->>'seed' = 'dhaka-demo';

select setseed(0.42); -- same rows every run

with
spots(area, lat, lng) as (values
  ('Mirpur 10', 23.8069, 90.3687), ('Mirpur 1', 23.7956, 90.3537), ('Pallabi', 23.8262, 90.3647),
  ('Uttara', 23.8759, 90.3795), ('Gulshan', 23.7925, 90.4078), ('Banani', 23.7940, 90.4043),
  ('Baridhara', 23.8007, 90.4185), ('Mohakhali', 23.7781, 90.4053), ('Tejgaon', 23.7639, 90.3990),
  ('Farmgate', 23.7573, 90.3897), ('Agargaon', 23.7774, 90.3787), ('Shyamoli', 23.7741, 90.3653),
  ('Mohammadpur', 23.7662, 90.3589), ('Gabtoli', 23.7833, 90.3449), ('Dhanmondi', 23.7461, 90.3742),
  ('Hazaribagh', 23.7340, 90.3650), ('Azimpur', 23.7270, 90.3850), ('Lalbagh', 23.7189, 90.3882),
  ('Kamrangirchar', 23.7228, 90.3720), ('Chawkbazar', 23.7158, 90.3967), ('Sadarghat', 23.7058, 90.4080),
  ('Wari', 23.7186, 90.4183), ('Jatrabari', 23.7104, 90.4349), ('Mugda', 23.7302, 90.4317),
  ('Motijheel', 23.7330, 90.4172), ('Paltan', 23.7365, 90.4120), ('Shahbagh', 23.7388, 90.3958),
  ('Malibagh', 23.7489, 90.4158), ('Khilgaon', 23.7516, 90.4257), ('Rampura', 23.7612, 90.4209),
  ('Badda', 23.7806, 90.4265), ('Bashundhara', 23.8193, 90.4526), ('Khilkhet', 23.8306, 90.4180),
  ('Kuril', 23.8197, 90.4207)
),
titles(slug, list) as (values
  ('pothole', array['Pothole by the bus stop', 'Deep pothole in the middle lane', 'Road surface broken after rain', 'Potholes outside the school gate']),
  ('garbage', array['Rubbish pile on the corner', 'Bins overflowing onto the footpath', 'Garbage dumped by the canal', 'Market waste not collected']),
  ('streetlight', array['Streetlight out three nights', 'Whole lane dark after 8pm', 'Flickering light by the mosque', 'Broken lamp post leaning over road']),
  ('water_leak', array['Water leak under the footpath', 'Burst pipe flooding the lane', 'Clean water bubbling between stones', 'Leaking main by the pharmacy']),
  ('drainage_waterlogging', array['Flooded lane after rain', 'Blocked drain, water standing', 'Open drain cover on the footpath', 'Knee-deep water at the junction']),
  ('graffiti', array['Graffiti on the boundary wall', 'Posters pasted over road signs', 'Vandalised bus shelter']),
  ('illegal_parking', array['Trucks parked across the footpath', 'Rickshaws blocking the junction', 'Cars double-parked outside the market']),
  ('traffic_signal', array['Traffic signal stuck on red', 'Signal dead at the crossing', 'Pedestrian light not working']),
  ('other', array['Fallen tree across one lane', 'Exposed electric wires', 'Broken footbridge step', 'Manhole cover missing'])
),
spot as (select row_number() over () as k, * from spots),
cat as (select row_number() over (order by display_order) as k, id, slug from issue_categories where is_active),
rows as (
  select
    n,
    1 + floor(random() * (select count(*) from spot))::int as spot_k,
    1 + floor(random() * (select count(*) from cat))::int as cat_k,
    random() as r_status, random() as r_photo, random() as r_age, random() as r_sev,
    random() as jlat, random() as jlng, random() as r_title
  from generate_series(1, 600) as n
),
shaped as (
  select
    r.*,
    case
      when r_status < 0.08 then 'submitted'
      when r_status < 0.30 then 'verified'
      when r_status < 0.42 then 'assigned'
      when r_status < 0.64 then 'in_progress'
      when r_status < 0.90 then 'resolved'
      when r_status < 0.94 then 'reopened'
      else 'rejected'
    end::issue_status as status,
    now() - (r_age * interval '120 days') as created,
    s.area, s.lat, s.lng, c.id as cat_id, c.slug as cat_slug
  from rows r
  join spot s on s.k = r.spot_k
  join cat c on c.k = r.cat_k
)
insert into issues (
  reporter_id, jurisdiction_id, category_id, structured_data, description,
  severity_score, ai_confidence, status, latitude, longitude, address,
  sla_due_at, created_at, updated_at
)
select
  (select id from profiles where role = 'citizen' order by created_at limit 1),
  (select id from jurisdictions where name = 'Dhaka' limit 1),
  cat_id,
  jsonb_build_object(
    'seed', 'dhaka-demo',
    'title', t.list[1 + floor(r_title * array_length(t.list, 1))::int],
    'area', area
  )
  -- ponytail: demo photos are the app's own sample images, by relative path; real reports carry imgbb links
  || case
       when cat_slug = 'pothole' and r_photo < 0.5 then '{"photo_url": "../img/issues/pothole.jpg", "thumb_url": "../img/issues/pothole-thumb.jpg"}'::jsonb
       when cat_slug = 'drainage_waterlogging' and r_photo < 0.3 then '{"photo_url": "../img/issues/flood.jpg", "thumb_url": "../img/issues/flood-thumb.jpg"}'::jsonb
       when cat_slug = 'drainage_waterlogging' and r_photo < 0.6 then '{"photo_url": "../img/issues/drain.jpg", "thumb_url": "../img/issues/drain-thumb.jpg"}'::jsonb
       else '{}'::jsonb
     end,
  'Demo report near ' || area || '. ' || t.list[1 + floor(r_title * array_length(t.list, 1))::int] || '.',
  round((0.15 + r_sev * 0.83)::numeric, 3),
  round((0.60 + r_sev * 0.39)::numeric, 3),
  status,
  -- about ±650 m around the neighbourhood centre, so neighbourhoods form natural groups on the map
  lat + (jlat - 0.5) * 0.012,
  lng + (jlng - 0.5) * 0.012,
  area || ', Dhaka',
  case when status in ('verified', 'assigned', 'in_progress') then created + interval '7 days' end,
  created,
  case when status = 'submitted' then created else created + (now() - created) * random() end
from shaped
join titles t on t.slug = cat_slug;

select status, count(*) from issues where structured_data->>'seed' = 'dhaka-demo' group by status order by 1;

commit;
