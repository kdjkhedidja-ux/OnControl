# Supabase

Project: `girpceoxxnnppdrzeoft` (eu-central-1) — https://girpceoxxnnppdrzeoft.supabase.co

Migrations in `migrations/` were applied in order. Every table has Row Level Security:
customers can read/write only their own sites, checks and channels; results, incidents,
agents and the audit log are read-only for them and written by the backend (service role).
`agent_secrets` and `agent_enrollments` are service-role only (RLS on, no policies, by design).
Customers can only move a remediation action from `pending_approval` to `approved`/`rejected`.
