-- Each journey draft starts a browser run and AI calls. Cap them per account, whatever the client does:
-- at most 2 waiting or running at once, and at most 20 started per hour.
create or replace function public.limit_journey_drafts() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_owner uuid;
  v_active int;
  v_hour int;
begin
  select owner_id into v_owner from sites where id = new.site_id;
  select count(*) filter (where d.status in ('pending', 'running') and d.updated_at > now() - interval '15 minutes'),
         count(*) filter (where d.created_at > now() - interval '1 hour')
    into v_active, v_hour
    from journey_drafts d join sites s on s.id = d.site_id
   where s.owner_id = v_owner;
  if v_active >= 2 then
    raise exception 'Two journeys are already being drafted. Wait for them to finish.' using errcode = 'P0001';
  end if;
  if v_hour >= 20 then
    raise exception 'Too many journey drafts this hour. Try again later.' using errcode = 'P0001';
  end if;
  return new;
end $$;

drop trigger if exists limit_journey_drafts on public.journey_drafts;
create trigger limit_journey_drafts before insert on public.journey_drafts
  for each row execute function public.limit_journey_drafts();

create index if not exists journey_drafts_site_created on public.journey_drafts (site_id, created_at);
