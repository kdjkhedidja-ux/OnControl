alter table public.notification_channels drop constraint notification_channels_kind_check;
alter table public.notification_channels add constraint notification_channels_kind_check
  check (kind in ('email','whatsapp','telegram','discord','slack','webhook'));
drop policy "channels all" on public.notification_channels;
create policy "channels read" on public.notification_channels for select to authenticated using (private.owns_site(site_id));
create policy "channels insert" on public.notification_channels for insert to authenticated
  with check (private.owns_site(site_id) and kind <> 'telegram');
create policy "channels update" on public.notification_channels for update to authenticated
  using (private.owns_site(site_id)) with check (private.owns_site(site_id));
create policy "channels delete" on public.notification_channels for delete to authenticated using (private.owns_site(site_id));
create table public.telegram_link_codes (
  code text primary key,
  site_id uuid not null references public.sites(id) on delete cascade,
  locale text not null default 'en',
  expires_at timestamptz not null default now() + interval '30 minutes',
  used_at timestamptz,
  created_at timestamptz not null default now()
);
alter table public.telegram_link_codes enable row level security;
comment on table public.telegram_link_codes is 'Service-role only: one-time Telegram link codes. RLS on, no policies by design.';
