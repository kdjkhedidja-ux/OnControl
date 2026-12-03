-- Public status page per site: /status/<slug>. Only checks given a public name are shown, under that name.
alter table public.sites
  add column status_enabled boolean not null default false,
  add column status_slug text unique check (status_slug ~ '^[a-z0-9](?:[a-z0-9-]{1,38}[a-z0-9])$'),
  add column status_title text check (length(status_title) <= 80);
alter table public.checks add column public_name text check (length(public_name) between 1 and 60);

-- Daily uptime per check (UTC days), computed in the database. Service role only.
create or replace function public.status_daily(p_site uuid, p_days int default 90)
returns table (check_id uuid, day date, ok_count bigint, total bigint)
language sql stable security definer set search_path = public as $$
  select r.check_id, (r.created_at at time zone 'utc')::date as day,
         count(*) filter (where r.ok), count(*)
  from public.check_results r
  join public.checks c on c.id = r.check_id
  where r.site_id = p_site and c.public_name is not null
    and r.created_at >= now() - make_interval(days => p_days)
  group by 1, 2
$$;
revoke all on function public.status_daily(uuid, int) from public, anon, authenticated;
grant execute on function public.status_daily(uuid, int) to service_role;
