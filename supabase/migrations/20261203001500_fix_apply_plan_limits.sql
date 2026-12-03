-- Fix: loop variable `c` shadowed the table alias `c` in the final UPDATE.
create or replace function public.apply_plan_limits(p_user uuid)
returns void language plpgsql security definer set search_path = '' as $$
declare lim public.plan_limits; s record; ck record; n_sites int := 0; n_http int := 0; n_browser int := 0; n_journey int := 0; cat text;
begin
  select l.* into lim from public.profiles p join public.plan_limits l on l.plan = p.plan where p.id = p_user;
  if lim.plan is null then return; end if;
  for s in select id from public.sites where owner_id = p_user order by created_at loop
    n_sites := n_sites + 1;
    if not lim.repair then update public.remediation_policies set mode = 'monitor' where site_id = s.id and mode <> 'monitor'; end if;
    for ck in select id, kind, config, interval_seconds from public.checks where site_id = s.id and enabled order by created_at loop
      cat := private.check_category(ck.kind, ck.config);
      continue when cat is null;
      if n_sites > lim.sites
         or (cat = 'http' and n_http >= lim.http_checks)
         or (cat = 'browser' and n_browser >= lim.browser_checks)
         or (cat = 'journey' and n_journey >= lim.journeys) then
        update public.checks set enabled = false where id = ck.id;
      elsif cat = 'http' then n_http := n_http + 1;
      elsif cat = 'browser' then n_browser := n_browser + 1;
      else n_journey := n_journey + 1;
      end if;
    end loop;
  end loop;
  -- second pass, once the excess is paused: slow down what checks faster than the plan allows
  update public.checks chk set interval_seconds = lim.min_interval_s
   from public.sites st where st.id = chk.site_id and st.owner_id = p_user and chk.enabled
     and chk.interval_seconds < lim.min_interval_s and private.check_category(chk.kind, chk.config) is not null;
end $$;
