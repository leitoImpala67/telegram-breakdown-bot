-- Run in Supabase Dashboard -> SQL Editor. UUID identifiers, RLS and private storage.
create extension if not exists pgcrypto;
create table if not exists public.drivers (
 id uuid primary key default gen_random_uuid(),
 telegram_id bigint not null unique,
 name text not null check (char_length(name) between 2 and 100),
 phone text not null,
 vehicle_number text not null,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table if not exists public.requests (
 id uuid primary key default gen_random_uuid(),
 driver_id uuid not null references public.drivers(id) on delete restrict,
 telegram_update_id bigint not null unique,
 description text not null,
 category text not null check (category in ('колесо','двигатель','тормоза','электрика','ДТП','другое')),
 urgency text not null check (urgency in ('могу ехать','нужна помощь','стою на трассе')),
 location text not null,
 cargo_status text not null check (cargo_status in ('гружёный','пустой')),
 status text not null default 'new' check (status in ('new','accepted','help_dispatched','closed')),
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table if not exists public.request_photos (
 id uuid primary key default gen_random_uuid(),
 request_id uuid not null references public.requests(id) on delete cascade,
 storage_path text not null,
 public_url text not null,
 telegram_file_id text not null,
 created_at timestamptz not null default now(),
 constraint request_photos_unique_file unique(request_id,telegram_file_id)
);
create table if not exists public.request_status_history (
 id uuid primary key default gen_random_uuid(),
 request_id uuid not null references public.requests(id) on delete cascade,
 status text not null check (status in ('new','accepted','help_dispatched','closed')),
 changed_by text not null,
 created_at timestamptz not null default now(),
 constraint request_status_history_unique_status unique(request_id,status)
);
create index if not exists idx_requests_driver_id on public.requests(driver_id);
create index if not exists idx_requests_status_created on public.requests(status,created_at desc);
create index if not exists idx_photos_request_id on public.request_photos(request_id);
create index if not exists idx_history_request_id on public.request_status_history(request_id,created_at desc);
create or replace function public.set_updated_at() returns trigger language plpgsql as $$ begin new.updated_at=now(); return new; end; $$;
drop trigger if exists drivers_updated_at on public.drivers;
create trigger drivers_updated_at before update on public.drivers for each row execute function public.set_updated_at();
drop trigger if exists requests_updated_at on public.requests;
create trigger requests_updated_at before update on public.requests for each row execute function public.set_updated_at();
-- Service-role backend only. Do not expose service_role key to clients.
alter table public.drivers enable row level security;
alter table public.requests enable row level security;
alter table public.request_photos enable row level security;
alter table public.request_status_history enable row level security;
-- No anon/authenticated policies are intentionally created: bot uses server-side service_role.
