-- Self-healing journeys: when a step's target disappears, the AI proposes a replacement that made the journey pass.
create table public.journey_repairs (
  id uuid primary key default gen_random_uuid(),
  check_id uuid not null references public.checks(id) on delete cascade,
  site_id uuid not null references public.sites(id) on delete cascade,
  step_index int not null check (step_index >= 0),
  old_step jsonb not null,
  new_step jsonb not null,
  reason text,
  status text not null default 'pending' check (status in ('pending', 'accepted', 'rejected')),
  created_at timestamptz not null default now(),
  decided_at timestamptz
);
create index journey_repairs_check on public.journey_repairs (check_id, status);
alter table public.journey_repairs enable row level security;
create policy "owners read repairs" on public.journey_repairs for select to authenticated using (private.owns_site(site_id));
create policy "owners decide repairs" on public.journey_repairs for update to authenticated
  using (private.owns_site(site_id) and status = 'pending')
  with check (private.owns_site(site_id) and status in ('accepted', 'rejected'));
