-- HeatGuard worker profiles
-- Run once in Supabase Dashboard -> SQL Editor -> New query.
-- This table stores one worker profile per authenticated Supabase user.

create table if not exists public.worker_profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  full_name text not null check (char_length(trim(full_name)) between 1 and 100),
  worker_profile text not null check (
    worker_profile in ('gig_worker', 'traffic_police', 'construction_worker')
  ),
  workload text not null default 'moderate' check (
    workload in ('light', 'moderate', 'heavy', 'very_heavy')
  ),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.worker_profiles enable row level security;

-- Remove inherited/default access first, then grant only the operations used by the app.
revoke all on table public.worker_profiles from anon, authenticated;
grant select, insert, update on public.worker_profiles to authenticated;

drop policy if exists "Users can view their own worker profile" on public.worker_profiles;
create policy "Users can view their own worker profile"
  on public.worker_profiles
  for select
  to authenticated
  using ((select auth.uid()) = id);

drop policy if exists "Users can create their own worker profile" on public.worker_profiles;
create policy "Users can create their own worker profile"
  on public.worker_profiles
  for insert
  to authenticated
  with check ((select auth.uid()) = id);

drop policy if exists "Users can update their own worker profile" on public.worker_profiles;
create policy "Users can update their own worker profile"
  on public.worker_profiles
  for update
  to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);
