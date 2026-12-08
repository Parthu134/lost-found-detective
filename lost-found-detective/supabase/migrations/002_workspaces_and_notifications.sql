-- Migration 002: Student/Investigator workspaces, match reviews, notifications, and audit logs.
-- Run this in the Supabase SQL Editor.

create extension if not exists pgcrypto;

-- 1. Profiles table (stores student & investigator identity + communication consent)
create table if not exists public.profiles (
  id uuid primary key default gen_random_uuid(),
  student_key text unique not null,
  full_name text not null,
  email text,
  phone_whatsapp text,
  preferred_channel text not null default 'email' check (preferred_channel in ('email', 'whatsapp', 'both')),
  contact_consent boolean not null default true,
  role text not null default 'student' check (role in ('student', 'investigator', 'admin')),
  created_at timestamptz not null default now()
);

-- 2. Non-destructive extensions to items table
alter table public.items
  add column if not exists reporter_id uuid references public.profiles(id) on delete set null,
  add column if not exists reporter_student_key text,
  add column if not exists reporter_name text,
  add column if not exists reporter_email text,
  add column if not exists reporter_phone text,
  add column if not exists preferred_channel text default 'email',
  add column if not exists contact_consent boolean default true,
  add column if not exists workflow_status text default 'reported';

create index if not exists items_reporter_key_idx on public.items(reporter_student_key);
create index if not exists items_workflow_status_idx on public.items(workflow_status);

-- 3. Investigator Match Reviews table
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

-- 4. Notification tracking table (never stores private clues or sensitive message bodies)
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

-- 5. Audit logs table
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

-- 6. Row Level Security (RLS) policies
-- Backend uses sb_secret_ / service_role which bypasses RLS and enforces RBAC.
-- Enabling RLS blocks direct unauthenticated/publishable client access to private clues, contact info, and logs.
alter table public.profiles enable row level security;
alter table public.items enable row level security;
alter table public.match_reviews enable row level security;
alter table public.notifications enable row level security;
alter table public.audit_logs enable row level security;
