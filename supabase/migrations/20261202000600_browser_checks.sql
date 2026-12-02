alter table public.checks drop constraint checks_kind_check;
alter table public.checks add constraint checks_kind_check
  check (kind in ('api','page','ssl','browser','service','tool','resource'));
