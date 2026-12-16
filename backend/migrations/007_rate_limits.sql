-- ============================================================
-- 007 — Per-user rate limits (spec §13), replacing Redis.
-- One row per (bucket, user): the current fixed window and its count.
-- shared/rate_limit.py upserts it atomically; a new window resets the
-- count, so the table stays at users × buckets rows with no cleanup job.
-- Unlogged: counters are throwaway, so skip WAL (lost on crash, which only
-- resets the limits).
-- ============================================================
create unlogged table rate_limits (
  bucket text not null,
  user_id text not null,
  window_id bigint not null,
  count integer not null,
  primary key (bucket, user_id)
);
