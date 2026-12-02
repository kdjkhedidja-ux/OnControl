alter table public.incidents add column parent_id uuid references public.incidents(id) on delete set null;
alter table public.incidents add column notify_after timestamptz;
create index on public.incidents(parent_id);
create index on public.incidents(status, notify_after) where last_alert_at is null;
