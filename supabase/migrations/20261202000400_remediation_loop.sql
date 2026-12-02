alter table public.agents add column actions jsonb not null default '{}'::jsonb;
alter table public.remediation_actions add column reason text;
alter table public.remediation_actions add column decided_via text;
create index on public.remediation_actions(site_id, requested_at desc);
