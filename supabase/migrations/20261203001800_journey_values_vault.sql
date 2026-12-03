-- Values typed by journeys (test-account passwords…) are kept in Supabase Vault (encrypted at rest),
-- never in checks.config. The step keeps only a reference "vault:<id>". Only the service role can read
-- the values back, and only for the check they were written for. Apply AFTER the matching code is live.

create or replace function private.seal_journey_values() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
  steps jsonb; st jsonb; sealed jsonb := '[]'::jsonb; ref uuid; keep uuid[] := '{}'; i int;
begin
  steps := new.config -> 'steps';
  if steps is null or jsonb_typeof(steps) <> 'array' then return new; end if;
  for i in 0 .. jsonb_array_length(steps) - 1 loop
    st := steps -> i;
    if st ->> 'action' = 'fill' and coalesce(st ->> 'value', '') <> '' then
      if st ->> 'value' ~ '^vault:[0-9a-f-]{36}$' then
        keep := keep || substr(st ->> 'value', 7)::uuid;      -- already sealed (only usable by its own check)
      else
        ref := vault.create_secret(st ->> 'value', 'journey:' || new.id::text || ':' || gen_random_uuid()::text,
                                   'journey:' || new.id::text);
        keep := keep || ref;
        st := jsonb_set(st, '{value}', to_jsonb('vault:' || ref::text));
      end if;
    end if;
    sealed := sealed || jsonb_build_array(st);
  end loop;
  new.config := jsonb_set(new.config, '{steps}', sealed);
  if tg_op = 'UPDATE' then   -- values no longer used by this check are destroyed
    begin
      delete from vault.secrets where description = 'journey:' || new.id::text and not (id = any(keep));
    exception when insufficient_privilege then null;
    end;
  end if;
  return new;
end $$;

drop trigger if exists seal_journey_values on public.checks;
create trigger seal_journey_values before insert or update of config on public.checks
  for each row execute function private.seal_journey_values();

create or replace function private.drop_journey_values() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  begin
    delete from vault.secrets where description = 'journey:' || old.id::text;
  exception when insufficient_privilege then null;
  end;
  return old;
end $$;
drop trigger if exists drop_journey_values on public.checks;
create trigger drop_journey_values after delete on public.checks
  for each row execute function private.drop_journey_values();

-- For the browser worker only: the steps of one check with its own values revealed.
create or replace function public.journey_steps_revealed(p_check uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare steps jsonb; st jsonb; out jsonb := '[]'::jsonb; v text; i int;
begin
  select config -> 'steps' into steps from public.checks where id = p_check;
  if steps is null or jsonb_typeof(steps) <> 'array' then return steps; end if;
  for i in 0 .. jsonb_array_length(steps) - 1 loop
    st := steps -> i;
    if st ->> 'value' ~ '^vault:[0-9a-f-]{36}$' then
      select decrypted_secret into v from vault.decrypted_secrets
       where id = substr(st ->> 'value', 7)::uuid and description = 'journey:' || p_check::text;
      st := jsonb_set(st, '{value}', to_jsonb(coalesce(v, '')));
    end if;
    out := out || jsonb_build_array(st);
  end loop;
  return out;
end $$;
revoke all on function public.journey_steps_revealed(uuid) from public, anon, authenticated;
grant execute on function public.journey_steps_revealed(uuid) to service_role;

-- Seal the values already stored, and remove them from drafts and repair proposals.
update public.checks set config = config where config ? 'steps';
update public.journey_drafts set steps = (
  select jsonb_agg(case when s ->> 'action' = 'fill' then s - 'value' || '{"value": ""}'::jsonb else s end)
  from jsonb_array_elements(steps) s) where jsonb_typeof(steps) = 'array';
update public.journey_repairs set
  old_step = case when old_step ->> 'action' = 'fill' then old_step || '{"value": ""}'::jsonb else old_step end,
  new_step = case when new_step ->> 'action' = 'fill' then new_step || '{"value": ""}'::jsonb else new_step end
where status <> 'pending';
