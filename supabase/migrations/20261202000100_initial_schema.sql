-- ============ OnControl core schema ============

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  locale text not null default 'en',
  created_at timestamptz not null default now()
);

create table public.sites (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  url text not null,
  created_at timestamptz not null default now()
);
create index on public.sites(owner_id);

create table public.notification_channels (
  id uuid primary key default gen_random_uuid(),
  site_id uuid not null references public.sites(id) on delete cascade,
  kind text not null check (kind in ('email','whatsapp')),
  target text not null,
  locale text not null default 'en',
  verified boolean not null default false,
  enabled boolean not null default true,
  created_at timestamptz not null default now()
);
create index on public.notification_channels(site_id);

create table public.checks (
  id uuid primary key default gen_random_uuid(),
  site_id uuid not null references public.sites(id) on delete cascade,
  kind text not null check (kind in ('api','page','ssl','service','tool','resource')),
  name text not null,
  config jsonb not null default '{}'::jsonb,
  interval_seconds int not null default 300 check (interval_seconds >= 60),
  enabled boolean not null default true,
  last_status text check (last_status in ('ok','failing','unknown')) default 'unknown',
  last_checked_at timestamptz,
  created_at timestamptz not null default now()
);
create index on public.checks(site_id);
create index on public.checks(enabled, last_checked_at);

create table public.agents (
  id uuid primary key default gen_random_uuid(),
  site_id uuid not null references public.sites(id) on delete cascade,
  hostname text,
  version text,
  status text not null default 'pending' check (status in ('pending','online','offline','revoked')),
  last_seen_at timestamptz,
  created_at timestamptz not null default now()
);
create index on public.agents(site_id);

create table public.agent_secrets (
  agent_id uuid primary key references public.agents(id) on delete cascade,
  key_hash text not null,
  created_at timestamptz not null default now()
);

create table public.agent_enrollments (
  id uuid primary key default gen_random_uuid(),
  site_id uuid not null references public.sites(id) on delete cascade,
  token_hash text not null unique,
  expires_at timestamptz not null default now() + interval '1 hour',
  used_at timestamptz,
  created_at timestamptz not null default now()
);

create table public.check_results (
  id bigint generated always as identity primary key,
  check_id uuid not null references public.checks(id) on delete cascade,
  site_id uuid not null references public.sites(id) on delete cascade,
  ok boolean not null,
  detail text,
  latency_ms int,
  data jsonb,
  created_at timestamptz not null default now()
);
create index on public.check_results(check_id, created_at desc);
create index on public.check_results(site_id, created_at desc);

create table public.incidents (
  id uuid primary key default gen_random_uuid(),
  site_id uuid not null references public.sites(id) on delete cascade,
  check_id uuid references public.checks(id) on delete set null,
  status text not null default 'open' check (status in ('open','resolved')),
  title text not null,
  ai_diagnosis text,
  started_at timestamptz not null default now(),
  resolved_at timestamptz,
  last_alert_at timestamptz
);
create index on public.incidents(site_id, status);
create index on public.incidents(check_id);

create table public.remediation_policies (
  site_id uuid primary key references public.sites(id) on delete cascade,
  mode text not null default 'monitor' check (mode in ('monitor','approve','auto')),
  allowed_actions jsonb not null default '{}'::jsonb,
  max_actions_per_hour int not null default 5 check (max_actions_per_hour between 0 and 60),
  updated_at timestamptz not null default now()
);

create table public.remediation_actions (
  id uuid primary key default gen_random_uuid(),
  site_id uuid not null references public.sites(id) on delete cascade,
  incident_id uuid references public.incidents(id) on delete set null,
  action_id text not null,
  status text not null default 'pending_approval'
    check (status in ('pending_approval','approved','rejected','executed','failed','expired')),
  requested_at timestamptz not null default now(),
  decided_by uuid references auth.users(id),
  decided_at timestamptz,
  executed_at timestamptz,
  output text
);
create index on public.remediation_actions(site_id, status);
create index on public.remediation_actions(incident_id);

create table public.audit_log (
  id bigint generated always as identity primary key,
  site_id uuid references public.sites(id) on delete cascade,
  actor text not null,
  event text not null,
  details jsonb,
  created_at timestamptz not null default now()
);
create index on public.audit_log(site_id, created_at desc);

-- ============ Helpers ============
create or replace function public.owns_site(p_site uuid)
returns boolean language sql stable security definer set search_path = ''
as $$ select exists (select 1 from public.sites s where s.id = p_site and s.owner_id = (select auth.uid())) $$;
revoke execute on function public.owns_site(uuid) from public, anon;
grant execute on function public.owns_site(uuid) to authenticated;

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = ''
as $$
begin
  insert into public.profiles (id, full_name, locale)
  values (new.id, new.raw_user_meta_data->>'full_name', coalesce(new.raw_user_meta_data->>'locale','en'));
  return new;
end $$;
revoke execute on function public.handle_new_user() from public, anon, authenticated;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

create or replace function public.handle_new_site()
returns trigger language plpgsql security definer set search_path = ''
as $$
begin
  insert into public.remediation_policies (site_id) values (new.id);
  insert into public.audit_log (site_id, actor, event) values (new.id, 'user:' || new.owner_id, 'site.created');
  return new;
end $$;
revoke execute on function public.handle_new_site() from public, anon, authenticated;
create trigger on_site_created after insert on public.sites
  for each row execute function public.handle_new_site();

-- ============ Row Level Security ============
alter table public.profiles enable row level security;
alter table public.sites enable row level security;
alter table public.notification_channels enable row level security;
alter table public.checks enable row level security;
alter table public.agents enable row level security;
alter table public.agent_secrets enable row level security;
alter table public.agent_enrollments enable row level security;
alter table public.check_results enable row level security;
alter table public.incidents enable row level security;
alter table public.remediation_policies enable row level security;
alter table public.remediation_actions enable row level security;
alter table public.audit_log enable row level security;

create policy "own profile read" on public.profiles for select to authenticated using (id = (select auth.uid()));
create policy "own profile update" on public.profiles for update to authenticated using (id = (select auth.uid())) with check (id = (select auth.uid()));

create policy "own sites read" on public.sites for select to authenticated using (owner_id = (select auth.uid()));
create policy "own sites insert" on public.sites for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "own sites update" on public.sites for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "own sites delete" on public.sites for delete to authenticated using (owner_id = (select auth.uid()));

create policy "channels all" on public.notification_channels for all to authenticated
  using (public.owns_site(site_id)) with check (public.owns_site(site_id));
create policy "checks all" on public.checks for all to authenticated
  using (public.owns_site(site_id)) with check (public.owns_site(site_id));
create policy "policies read" on public.remediation_policies for select to authenticated using (public.owns_site(site_id));
create policy "policies update" on public.remediation_policies for update to authenticated
  using (public.owns_site(site_id)) with check (public.owns_site(site_id));

create policy "agents read" on public.agents for select to authenticated using (public.owns_site(site_id));
create policy "results read" on public.check_results for select to authenticated using (public.owns_site(site_id));
create policy "incidents read" on public.incidents for select to authenticated using (public.owns_site(site_id));
create policy "actions read" on public.remediation_actions for select to authenticated using (public.owns_site(site_id));
create policy "audit read" on public.audit_log for select to authenticated using (public.owns_site(site_id));

create policy "actions decide" on public.remediation_actions for update to authenticated
  using (public.owns_site(site_id) and status = 'pending_approval')
  with check (public.owns_site(site_id) and status in ('approved','rejected') and decided_by = (select auth.uid()));
revoke update on public.remediation_actions from authenticated;
grant update (status, decided_by, decided_at) on public.remediation_actions to authenticated;
