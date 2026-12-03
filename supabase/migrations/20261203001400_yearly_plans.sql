-- Yearly billing: 10 months' price for 12 (2 months free). Prices are VAT included.
alter table public.plan_limits add column price_year_eur numeric;
update public.plan_limits set price_year_eur = price_eur * 10;
alter table public.profiles add column plan_interval text check (plan_interval in ('month', 'year'));
