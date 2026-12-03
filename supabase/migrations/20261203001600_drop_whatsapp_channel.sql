-- WhatsApp alerts were never offered; remove the channel kind.
alter table public.notification_channels drop constraint notification_channels_kind_check;
alter table public.notification_channels add constraint notification_channels_kind_check
  check (kind in ('email','telegram','discord','slack','webhook'));
