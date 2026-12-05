-- Telegram links and alert idempotency are managed by the HeatGuard backend.
-- Run once in Supabase Dashboard -> SQL Editor -> New query.

create table if not exists public.telegram_link_tokens (
  token_hash text primary key check (token_hash ~ '^[a-f0-9]{64}$'),
  user_id uuid not null references auth.users (id) on delete cascade,
  expires_at timestamptz not null,
  consumed_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists telegram_link_tokens_user_id_idx
  on public.telegram_link_tokens (user_id);

create index if not exists telegram_link_tokens_expires_at_idx
  on public.telegram_link_tokens (expires_at);

create table if not exists public.telegram_connections (
  user_id uuid primary key references auth.users (id) on delete cascade,
  telegram_chat_id text not null unique,
  telegram_username text,
  linked_at timestamptz not null default now()
);

create table if not exists public.telegram_alert_deliveries (
  user_id uuid not null references auth.users (id) on delete cascade,
  event_id uuid not null,
  created_at timestamptz not null default now(),
  primary key (user_id, event_id)
);

alter table public.telegram_link_tokens enable row level security;
alter table public.telegram_connections enable row level security;
alter table public.telegram_alert_deliveries enable row level security;

revoke all on table public.telegram_link_tokens from anon, authenticated;
revoke all on table public.telegram_connections from anon, authenticated;
revoke all on table public.telegram_alert_deliveries from anon, authenticated;

grant all on table public.telegram_link_tokens to service_role;
grant all on table public.telegram_connections to service_role;
grant all on table public.telegram_alert_deliveries to service_role;
