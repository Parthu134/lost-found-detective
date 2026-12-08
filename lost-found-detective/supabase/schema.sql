create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid unique,
  student_key text unique not null,
  full_name text not null,
  email text,
  phone_whatsapp text,
  institution text,
  preferred_channel text not null default 'email' check (preferred_channel in ('email', 'whatsapp', 'both')),
  contact_consent boolean not null default true,
  role text not null default 'student' check (role in ('student', 'investigator', 'admin')),
  created_at timestamptz not null default now()
);

create table if not exists public.items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid,
  item_type text not null check (item_type in ('lost', 'found')),
  title text not null,
  category text not null,
  description text not null,
  location text not null,
  reported_at timestamptz not null,
  image_url text not null,
  visual_hash text,
  dominant_color jsonb,
  private_clue text,
  status text not null default 'open' check (status in ('open', 'matched', 'recovered')),
  reporter_id uuid references public.profiles(id) on delete set null,
  reporter_student_key text,
  reporter_name text,
  reporter_email text,
  reporter_phone text,
  preferred_channel text default 'email',
  contact_consent boolean default true,
  workflow_status text default 'reported',
  created_at timestamptz not null default now()
);

create index if not exists items_type_status_idx on public.items(item_type, status);
create index if not exists items_created_at_idx on public.items(created_at desc);
create index if not exists items_reporter_key_idx on public.items(reporter_student_key);
create index if not exists items_user_id_idx on public.items(user_id);
create index if not exists items_workflow_status_idx on public.items(workflow_status);
create index if not exists profiles_user_id_idx on public.profiles(user_id);

create table if not exists public.match_reviews (
  id uuid primary key default gen_random_uuid(),
  lost_item_id uuid not null references public.items(id) on delete cascade,
  found_item_id uuid not null references public.items(id) on delete cascade,
  similarity_score numeric(5,2),
  review_status text not null default 'pending' check (review_status in ('pending', 'approved', 'rejected', 'further_review')),
  reviewed_by text,
  notes text,
  verification_status text not null default 'not_started' check (verification_status in ('not_started', 'pending', 'verified', 'inconclusive', 'failed')),
  handover_scheduled_at timestamptz,
  handover_notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (lost_item_id, found_item_id)
);

create table if not exists public.notifications (
  id uuid primary key default gen_random_uuid(),
  match_id text not null,
  lost_item_id uuid references public.items(id) on delete set null,
  found_item_id uuid references public.items(id) on delete set null,
  recipient_id text not null,
  recipient_role text not null check (recipient_role in ('lost_reporter', 'found_reporter')),
  channel text not null check (channel in ('email', 'whatsapp')),
  notification_type text not null,
  template_id text not null,
  delivery_status text not null default 'pending' check (delivery_status in ('pending', 'sent', 'delivered', 'failed')),
  provider_message_id text,
  error_detail text,
  initiated_by text not null,
  created_at timestamptz not null default now()
);

create index if not exists notifications_match_idx on public.notifications(match_id, created_at desc);

create table if not exists public.audit_logs (
  id uuid primary key default gen_random_uuid(),
  actor_role text not null,
  actor_id text not null,
  action text not null,
  target_type text not null,
  target_id text not null,
  summary text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.recovery_records (
  id uuid primary key default gen_random_uuid(),
  recovery_ref text unique not null,
  item_title text not null,
  item_category text,
  item_type text,
  recovered_at timestamptz not null,
  recovery_status text not null default 'RETURNED_TO_OWNER',
  handover_confirmed boolean not null default true,
  created_at timestamptz not null default now()
);

create index if not exists recovery_records_recovered_at_idx on public.recovery_records(recovered_at desc);

alter table public.profiles enable row level security;
alter table public.items enable row level security;
alter table public.match_reviews enable row level security;
alter table public.notifications enable row level security;
alter table public.audit_logs enable row level security;
alter table public.recovery_records enable row level security;

drop policy if exists "Users read own profile" on public.profiles;
create policy "Users read own profile"
  on public.profiles for select
  to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Users read own items" on public.items;
create policy "Users read own items"
  on public.items for select
  to authenticated
  using (auth.uid() = user_id);
