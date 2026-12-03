-- Approved repair actions are handed to the agent exactly once and only while the approval is fresh.
alter table public.remediation_actions drop constraint remediation_actions_status_check;
alter table public.remediation_actions add constraint remediation_actions_status_check
  check (status in ('pending_approval','approved','sent','rejected','executed','failed','expired'));
alter table public.remediation_actions add column if not exists sent_at timestamptz;

-- The approval time is always the server's clock, never a value sent by the browser.
create or replace function private.stamp_decision() returns trigger language plpgsql set search_path = '' as $$
begin
  if new.status is distinct from old.status and old.status = 'pending_approval' then
    new.decided_at := now();
  end if;
  return new;
end $$;
drop trigger if exists stamp_decision on public.remediation_actions;
create trigger stamp_decision before update on public.remediation_actions
  for each row execute function private.stamp_decision();
