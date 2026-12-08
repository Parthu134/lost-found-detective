-- Migration 004: Minimal privacy-preserving recovery transaction ledger.
-- Stores non-sensitive recovery proof separate from active reports so recovered items can be deleted safely.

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

alter table public.recovery_records enable row level security;
