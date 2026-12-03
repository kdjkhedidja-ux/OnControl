-- Subscription plans: limits live in the database and are enforced by triggers, so no client can go around them.
create table public.plan_limits (
  plan text primary key,
  price_eur numeric not null,
  sites int not null,
  http_checks int not null,        -- api, page, ssl
  min_interval_s int not null,
  browser_checks int not null,     -- browser checks without steps
  journeys int not null,           -- browser checks with steps
  repair boolean not null,         -- approve / auto remediation allowed
  sort int not null
);
insert into public.plan_limits values
  ('free',      0,  1,   5, 300,  1,  0, false, 0),
  ('starter',   9,  3,  30,  60,  5,  2, true,  1),
  ('pro',      29, 10, 100,  60, 20, 10, true,  2),
  ('business', 79, 30, 300,  60, 60, 30, true,  3);
alter table public.plan_limits enable row level security;
create policy "plans are public" on public.plan_limits for select to anon, authenticated using (true);

alter table public.profiles
  add column plan text not null default 'free' references public.plan_limits(plan),
  add column plan_status text,
  add column plan_renews_at timestamptz,
  add column stripe_customer_id text unique,
  add column stripe_subscription_id text unique;

-- Users may change their name and language, never their plan or billing fields (only the service, via Stripe).
revoke update on public.profiles from authenticated, anon;
grant update (full_name, locale) on public.profiles to authenticated;

create or replace function private.limits_of_site(p_site uuid)
returns public.plan_limits language sql stable security definer set search_path = '' as $$
  select l.* from public.sites s join public.profiles p on p.id = s.owner_id
  join public.plan_limits l on l.plan = p.plan where s.id = p_site
$$;

create or replace function private.check_category(kind text, config jsonb)
returns text language sql immutable as $$
  select case when kind in ('api','page','ssl') then 'http'
              when kind = 'browser' and config ? 'steps' then 'journey'
              when kind = 'browser' then 'browser' end
$$;

create or replace function private.enforce_check_limits()
returns trigger language plpgsql security definer set search_path = '' as $$
declare
  lim public.plan_limits;
  cat text := private.check_category(new.kind, new.config);
  owner uuid;
  used int;
  cap int;
begin
  if cat is null or not new.enabled then return new; end if;   -- agent-reported checks are free; disabled ones don't count
  lim := private.limits_of_site(new.site_id);
  if lim.plan is null then return new; end if;
  if new.interval_seconds < lim.min_interval_s then
    raise exception 'plan_limit:interval' using hint = lim.min_interval_s::text;
  end if;
  select owner_id into owner from public.sites where id = new.site_id;
  select count(*) into used from public.checks c join public.sites s on s.id = c.site_id
   where s.owner_id = owner and c.enabled and c.id <> new.id and private.check_category(c.kind, c.config) = cat;
  cap := case cat when 'http' then lim.http_checks when 'browser' then lim.browser_checks else lim.journeys end;
  if used >= cap then
    raise exception 'plan_limit:%', cat using hint = cap::text;
  end if;
  return new;
end $$;
create trigger enforce_check_limits before insert or update of kind, config, interval_seconds, enabled on public.checks
  for each row execute function private.enforce_check_limits();

create or replace function private.enforce_site_limits()
returns trigger language plpgsql security definer set search_path = '' as $$
declare cap int; used int;
begin
  select l.sites into cap from public.profiles p join public.plan_limits l on l.plan = p.plan where p.id = new.owner_id;
  select count(*) into used from public.sites where owner_id = new.owner_id;
  if cap is not null and used >= cap then
    raise exception 'plan_limit:sites' using hint = cap::text;
  end if;
  return new;
end $$;
create trigger enforce_site_limits before insert on public.sites for each row execute function private.enforce_site_limits();

create or replace function private.enforce_repair_limits()
returns trigger language plpgsql security definer set search_path = '' as $$
declare lim public.plan_limits;
begin
  if new.mode = 'monitor' then return new; end if;
  lim := private.limits_of_site(new.site_id);
  if lim.plan is not null and not lim.repair then
    raise exception 'plan_limit:repair';
  end if;
  return new;
end $$;
create trigger enforce_repair_limits before insert or update of mode on public.remediation_policies
  for each row execute function private.enforce_repair_limits();

-- After a downgrade: keep the oldest items within the new limits, pause the rest (nothing is deleted).
create or replace function public.apply_plan_limits(p_user uuid)
returns void language plpgsql security definer set search_path = '' as $$
declare lim public.plan_limits; s record; c record; n_sites int := 0; n_http int := 0; n_browser int := 0; n_journey int := 0; cat text;
begin
  select l.* into lim from public.profiles p join public.plan_limits l on l.plan = p.plan where p.id = p_user;
  if lim.plan is null then return; end if;
  for s in select id from public.sites where owner_id = p_user order by created_at loop
    n_sites := n_sites + 1;
    if not lim.repair then update public.remediation_policies set mode = 'monitor' where site_id = s.id and mode <> 'monitor'; end if;
    for c in select id, kind, config, interval_seconds from public.checks where site_id = s.id and enabled order by created_at loop
      cat := private.check_category(c.kind, c.config);
      continue when cat is null;
      if n_sites > lim.sites
         or (cat = 'http' and n_http >= lim.http_checks)
         or (cat = 'browser' and n_browser >= lim.browser_checks)
         or (cat = 'journey' and n_journey >= lim.journeys) then
        update public.checks set enabled = false where id = c.id;
      elsif cat = 'http' then n_http := n_http + 1;
      elsif cat = 'browser' then n_browser := n_browser + 1;
      else n_journey := n_journey + 1;
      end if;
    end loop;
  end loop;
  -- second pass, once the excess is paused: slow down what checks faster than the plan allows
  update public.checks c set interval_seconds = lim.min_interval_s
   from public.sites st where st.id = c.site_id and st.owner_id = p_user and c.enabled
     and c.interval_seconds < lim.min_interval_s and private.check_category(c.kind, c.config) is not null;
end $$;
revoke all on function public.apply_plan_limits(uuid) from public, anon, authenticated;
grant execute on function public.apply_plan_limits(uuid) to service_role;
