-- AI explores the real site once (in the browser worker) to turn a plain-language journey into steps.
create table public.journey_drafts (
  id uuid primary key default gen_random_uuid(),
  site_id uuid not null references public.sites(id) on delete cascade,
  url text not null check (url ~ '^https?://'),
  description text not null check (length(description) between 3 and 2000),
  status text not null default 'pending' check (status in ('pending', 'running', 'done', 'failed')),
  steps jsonb not null default '[]',
  progress text,
  error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index journey_drafts_pending on public.journey_drafts (created_at) where status = 'pending';
alter table public.journey_drafts enable row level security;
create policy "owners read drafts" on public.journey_drafts for select to authenticated using (private.owns_site(site_id));
create policy "owners request drafts" on public.journey_drafts for insert to authenticated
  with check (private.owns_site(site_id) and status = 'pending' and steps = '[]'::jsonb);
