-- Per-task AI models: a draft can be forced to one model (service only), and records which model recorded it.
alter table public.journey_drafts add column model text, add column used_model text;
drop policy "owners request drafts" on public.journey_drafts;
create policy "owners request drafts" on public.journey_drafts for insert to authenticated
  with check (private.owns_site(site_id) and status = 'pending' and steps = '[]'::jsonb and model is null and used_model is null);

-- Service-only queue to compare AI models on real inputs (no policies: invisible to users).
create table public.ai_evals (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('diagnosis', 'remediation')),
  model text not null,
  input jsonb not null,
  output jsonb,
  status text not null default 'pending' check (status in ('pending', 'done', 'failed')),
  ms int,
  created_at timestamptz not null default now()
);
alter table public.ai_evals enable row level security;
