-- Supabase security advisor: the journey-draft trigger function is not an RPC; pin search_path.
revoke execute on function public.limit_journey_drafts() from public, anon, authenticated;
alter function private.check_category set search_path = '';
