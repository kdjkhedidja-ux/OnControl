create schema if not exists private;
revoke all on schema private from public, anon;
grant usage on schema private to authenticated;
alter function public.owns_site(uuid) set schema private;
alter function public.handle_new_user() set schema private;
alter function public.handle_new_site() set schema private;
comment on table public.agent_secrets is 'Service-role only: agent key hashes. RLS on, no policies by design.';
comment on table public.agent_enrollments is 'Service-role only: one-time enrollment tokens. RLS on, no policies by design.';
