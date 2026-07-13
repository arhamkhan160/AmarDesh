-- ============================================================
-- 005 — notification-service (spec §4.5, trigger matrix §11)
-- ============================================================

create table notification_templates (
  id uuid primary key default uuid_generate_v4(),
  code text not null,
  channel text not null check (channel in ('push', 'sms', 'email')),
  language text not null default 'bn',
  subject text,
  body_template text not null,
  unique (code, channel, language)
);

create type notification_status as enum ('queued', 'sent', 'delivered', 'failed');

create table notifications (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references profiles(id),
  template_code text not null,
  channel text not null,
  payload jsonb,
  status notification_status not null default 'queued',
  sent_at timestamptz,
  read_at timestamptz,
  created_at timestamptz not null default now()
);

create index idx_notifications_user on notifications(user_id);
create index idx_notifications_status on notifications(status);

create table notification_preferences (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references profiles(id),
  channel text not null,
  category text not null,
  enabled boolean not null default true,
  unique (user_id, channel, category)
);

-- ── Seed: bn/en push templates for every event in the §11 trigger matrix ──
-- (sms/email variants for the rows that need them can be added the same way;
-- push is seeded for all of them so the matrix is functional end-to-end.)
insert into notification_templates (code, channel, language, subject, body_template) values
  ('issue_pending_review', 'push', 'bn', null, 'আপনার রিপোর্টটি পর্যালোচনার জন্য পাঠানো হয়েছে।'),
  ('issue_pending_review', 'push', 'en', null, 'Your report has been sent for review.'),

  ('issue_verified', 'push', 'bn', null, 'আপনার রিপোর্টটি যাচাই করা হয়েছে এবং সংশ্লিষ্ট কর্তৃপক্ষের কাছে পাঠানো হয়েছে।'),
  ('issue_verified', 'push', 'en', null, 'Your report has been verified and sent to the responsible authority.'),

  ('issue_assigned', 'push', 'bn', null, 'একজন কর্তৃপক্ষ আপনার রিপোর্টটি গ্রহণ করেছেন।'),
  ('issue_assigned', 'push', 'en', null, 'An authority has taken ownership of your report.'),

  ('issue_resolved', 'push', 'bn', null, 'আপনার রিপোর্ট করা সমস্যাটি সমাধান করা হয়েছে।'),
  ('issue_resolved', 'push', 'en', null, 'The issue you reported has been resolved.'),
  ('issue_resolved', 'sms', 'bn', null, 'আপনার রিপোর্ট করা সমস্যাটি সমাধান করা হয়েছে। - YourBD.ai'),
  ('issue_resolved', 'sms', 'en', null, 'The issue you reported has been resolved. - YourBD.ai'),

  ('issue_rejected', 'push', 'bn', null, 'আপনার রিপোর্টটি প্রত্যাখ্যান করা হয়েছে। কারণ: {{reason}}'),
  ('issue_rejected', 'push', 'en', null, 'Your report was rejected. Reason: {{reason}}'),

  ('issue_duplicate', 'push', 'bn', null, 'আপনার রিপোর্টটি ইতিমধ্যে বিদ্যমান একটি রিপোর্টের সদৃশ বলে চিহ্নিত হয়েছে।'),
  ('issue_duplicate', 'push', 'en', null, 'Your report was marked as a duplicate of an existing report.'),

  ('issue_escalated', 'push', 'bn', null, 'একটি রিপোর্ট সময়সীমা অতিক্রম করায় আপনার এখতিয়ারে উন্নীত হয়েছে।'),
  ('issue_escalated', 'push', 'en', null, 'A report missed its SLA and has been escalated to your jurisdiction.'),

  ('issue_reopened', 'push', 'bn', null, 'সমাধান করা একটি রিপোর্ট নিয়ে বিরোধ উত্থাপিত হয়েছে।'),
  ('issue_reopened', 'push', 'en', null, 'A dispute has been raised on a resolved report.'),

  ('business_kyc_result', 'push', 'bn', null, 'আপনার ব্যবসা যাচাইকরণের ফলাফল: {{status}}'),
  ('business_kyc_result', 'push', 'en', null, 'Your business verification result: {{status}}'),
  ('business_kyc_result', 'email', 'bn', 'ব্যবসা যাচাইকরণ', 'আপনার ব্যবসা যাচাইকরণের ফলাফল: {{status}}'),
  ('business_kyc_result', 'email', 'en', 'Business Verification', 'Your business verification result: {{status}}'),

  ('sponsorship_confirmed', 'push', 'bn', null, 'আপনার স্পনসরশিপ নিশ্চিত হয়েছে।'),
  ('sponsorship_confirmed', 'push', 'en', null, 'Your sponsorship has been confirmed.'),
  ('sponsorship_confirmed', 'sms', 'bn', null, 'আপনার স্পনসরশিপ নিশ্চিত হয়েছে। - YourBD.ai'),
  ('sponsorship_confirmed', 'sms', 'en', null, 'Your sponsorship has been confirmed. - YourBD.ai'),

  ('sponsorship_released', 'push', 'bn', null, 'আপনার স্পনসর করা সমস্যাটি সমাধান হয়েছে এবং তহবিল ছাড় করা হয়েছে।'),
  ('sponsorship_released', 'push', 'en', null, 'The issue you sponsored has been fixed and funds released.'),
  ('sponsorship_released', 'sms', 'bn', null, 'আপনার স্পনসর করা সমস্যাটি সমাধান হয়েছে। - YourBD.ai'),
  ('sponsorship_released', 'sms', 'en', null, 'The issue you sponsored has been fixed. - YourBD.ai'),

  ('bid_won', 'push', 'bn', null, 'অভিনন্দন! আপনার বিড জয়ী হয়েছে।'),
  ('bid_won', 'push', 'en', null, 'Congratulations! Your bid has won.'),
  ('bid_won', 'sms', 'bn', null, 'অভিনন্দন! আপনার বিড জয়ী হয়েছে। - YourBD.ai'),
  ('bid_won', 'sms', 'en', null, 'Congratulations! Your bid has won. - YourBD.ai'),

  ('bid_lost', 'push', 'bn', null, 'দুঃখিত, এই কাজের জন্য অন্য একটি বিড নির্বাচিত হয়েছে।'),
  ('bid_lost', 'push', 'en', null, 'Sorry, another bid was selected for this job.'),

  ('commission_due', 'push', 'bn', null, 'একটি কমিশন পেমেন্ট বাকি আছে।'),
  ('commission_due', 'push', 'en', null, 'A commission payment is due.'),
  ('commission_due', 'email', 'bn', 'কমিশন বকেয়া', 'একটি কমিশন পেমেন্ট বাকি আছে।'),
  ('commission_due', 'email', 'en', 'Commission Due', 'A commission payment is due.'),

  ('redemption_confirmed', 'push', 'bn', null, 'আপনার রিওয়ার্ড রিডিম নিশ্চিত হয়েছে।'),
  ('redemption_confirmed', 'push', 'en', null, 'Your reward redemption is confirmed.'),

  ('redemption_expired', 'push', 'bn', null, 'আপনার রিডিমকৃত রিওয়ার্ডের মেয়াদ শেষ হয়েছে, পয়েন্ট ফেরত দেওয়া হয়েছে।'),
  ('redemption_expired', 'push', 'en', null, 'Your redemption expired and points were refunded.'),

  ('tier_upgraded', 'push', 'bn', null, 'অভিনন্দন! আপনি একটি নতুন টিয়ারে উন্নীত হয়েছেন।'),
  ('tier_upgraded', 'push', 'en', null, 'Congratulations! You have been upgraded to a new tier.'),

  ('leaderboard_rank', 'push', 'bn', null, 'আপনি এই মাসের লিডারবোর্ডে শীর্ষ ৩-এ স্থান পেয়েছেন!'),
  ('leaderboard_rank', 'push', 'en', null, 'You reached the top 3 on this period''s leaderboard!'),

  ('merit_awarded', 'push', 'bn', null, 'আপনার ব্যবসা একটি নতুন মেরিট ব্যাজ অর্জন করেছে।'),
  ('merit_awarded', 'push', 'en', null, 'Your business earned a new merit badge.'),
  ('merit_awarded', 'email', 'bn', 'নতুন মেরিট ব্যাজ', 'আপনার ব্যবসা একটি নতুন মেরিট ব্যাজ অর্জন করেছে।'),
  ('merit_awarded', 'email', 'en', 'New Merit Badge', 'Your business earned a new merit badge.');
