-- Agent checks belong to the server that reports them; repair actions target one server.
alter table public.checks add column if not exists agent_id uuid references public.agents(id) on delete cascade;
alter table public.remediation_actions add column if not exists target_agent_id uuid references public.agents(id) on delete set null;
update public.checks c set agent_id = a.id from public.agents a
 where c.kind in ('service','tool','resource') and c.agent_id is null and a.site_id = c.site_id
   and (select count(*) from public.agents x where x.site_id = c.site_id) = 1;
create index if not exists checks_agent_idx on public.checks(agent_id);
create index if not exists actions_target_agent_idx on public.remediation_actions(target_agent_id);
