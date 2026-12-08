-- Migration 003: Supabase Auth user_id linkage, institution field, and strict RLS policies.
-- Safe to run on top of schema.sql / migration 002.

alter table public.profiles
  add column if not exists user_id uuid unique,
  add column if not exists institution text;

alter table public.items
  add column if not exists user_id uuid;

create index if not exists profiles_user_id_idx on public.profiles(user_id);
create index if not exists items_user_id_idx on public.items(user_id);

-- Replace permissive policies if any and enforce RLS:
-- Authenticated students can only select their own profile and their own items via Supabase client;
-- all cross-user matching, private clues, reviews, notifications, and admin actions go through the Python backend.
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
