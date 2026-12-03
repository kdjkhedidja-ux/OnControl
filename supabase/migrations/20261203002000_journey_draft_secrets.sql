alter table public.journey_drafts add column if not exists secrets jsonb;
comment on column public.journey_drafts.secrets is 'Test-account values typed in their own fields. Never sent to the AI (it sees {{login}} / {{password}}); cleared as soon as the recording ends.';
