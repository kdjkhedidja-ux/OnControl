#!/usr/bin/env bash
# Connects the demo store to STAGING OnControl and starts the live demo shown on https://oncontrol.app/demo.
#
#   sudo bash deploy/demo/connect-staging.sh        (after deploy/demo/setup.sh and deploy/staging/setup.sh)
#
# Creates (once) a demo account, the "Atlas Supply" site, its checks, automatic repairs and a webhook alert
# channel in the staging database; installs the agent from this checkout pointing at the staging API; publishes
# the site through /public/demo; and starts a timer that breaks the store every 12 minutes.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
BASE=/opt/oncontrol-staging
E="$BASE/supabase/.env"; S="$BASE/staging.env"
[ -f "$E" ] && [ -f "$S" ] || { echo "✗ run deploy/staging/setup.sh first"; exit 1; }
API="https://staging-api.oncontrol.app"
EMAIL="demo@oncontrol.app"
step() { echo; echo "→ $*"; }
val() { grep "^$1=" "$2" | cut -d= -f2-; }
SVC="$(val SERVICE_ROLE_KEY "$E")"; PGPW="$(val POSTGRES_PASSWORD "$E")"
sql() { docker exec -i -e PGPASSWORD="$PGPW" supabase-db psql -h 127.0.0.1 -U postgres -d postgres -v ON_ERROR_STOP=1 -qtA "$@"; }

step "Demo account ($EMAIL, cannot be signed into: random password, never shown)"
UID_="$(sql -c "select id from auth.users where email='$EMAIL'")"
if [ -z "$UID_" ]; then
  PW="$(openssl rand -base64 33)"
  UID_="$(curl -fsS http://127.0.0.1:8000/auth/v1/admin/users -H "apikey: $SVC" -H "Authorization: Bearer $SVC" \
           -H 'Content-Type: application/json' -d "{\"email\":\"$EMAIL\",\"password\":\"$PW\",\"email_confirm\":true}" \
         | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')"
fi
sql -c "update public.profiles set plan='business', plan_status='active', full_name='Live demo' where id='$UID_';"

step "Site, checks, automatic repairs, alert channel"
SITE="$(sql -c "select id from public.sites where owner_id='$UID_' and name='Atlas Supply' limit 1")"
[ -n "$SITE" ] || SITE="$(sql -c "insert into public.sites(owner_id,name,url) values ('$UID_','Atlas Supply','https://demo.oncontrol.app') returning id" | head -1)"
sql <<SQL
insert into public.checks(site_id,kind,name,config,interval_seconds,enabled,public_name)
select '$SITE','page','Store home page','{"url":"https://demo.oncontrol.app/","contains":"Atlas Supply"}'::jsonb,60,true,'Store'
where not exists (select 1 from public.checks where site_id='$SITE' and name='Store home page');
insert into public.checks(site_id,kind,name,config,interval_seconds,enabled,public_name)
select '$SITE','api','Health API','{"url":"https://demo.oncontrol.app/api/health","expect_json_key":"status"}'::jsonb,60,true,'API'
where not exists (select 1 from public.checks where site_id='$SITE' and name='Health API');
insert into public.remediation_policies(site_id,mode,max_actions_per_hour) values ('$SITE','auto',12)
on conflict (site_id) do update set mode='auto', max_actions_per_hour=12;
insert into public.notification_channels(site_id,kind,target,locale,verified,enabled)
select '$SITE','webhook','$API/demo/inbox','en',true,true
where not exists (select 1 from public.notification_channels where site_id='$SITE' and kind='webhook');
SQL

step "Agent (this checkout's installer, pointed at staging; the agent's SHA-256 is still checked against the website)"
TOKEN="oce_$(openssl rand -base64 24 | tr '+/' '-_' | tr -d '=')"
HASH="$(printf '%s' "$TOKEN" | sha256sum | cut -d' ' -f1)"
sql -c "insert into public.agent_enrollments(site_id,token_hash,expires_at) values ('$SITE','$HASH',now()+interval '15 minutes');"
AGENT="$ROOT/server/agent_dist/oncontrol_agent.py"
VERSION="$(python3 -c 'import re,sys; print(re.search(r"^VERSION = \"([\d.]+)\"", open(sys.argv[1]).read(), re.M).group(1))' "$AGENT")"
SHA="$(sha256sum "$AGENT" | cut -d' ' -f1)"
INST="$(mktemp)"; trap 'rm -f "$INST"' EXIT
sed -e "s#__API__#$API#g" -e "s#__VERSION__#$VERSION#g" -e "s#__SHA256__#$SHA#g" -e "s#__SITE__#https://oncontrol.app#g" \
  "$ROOT/server/agent_dist/install.sh" > "$INST"
bash "$INST" "$TOKEN"

step "Publish the site as the live demo"
if grep -q '^DEMO_SITE_ID=' "$S"; then sed -i "s#^DEMO_SITE_ID=.*#DEMO_SITE_ID=$SITE#" "$S"; else echo "DEMO_SITE_ID=$SITE" >> "$S"; fi
(cd "$BASE/app/deploy/staging" && docker compose up -d --force-recreate api >/dev/null)

step "Timer: one incident every 12 minutes"
cat > /etc/systemd/system/oncontrol-demo-cycle.service <<'UNIT'
[Unit]
Description=OnControl live demo: break the demo store (OnControl repairs it)
[Service]
Type=oneshot
ExecStart=/usr/local/bin/oc-demo cycle
UNIT
cat > /etc/systemd/system/oncontrol-demo-cycle.timer <<'UNIT'
[Unit]
Description=OnControl live demo cycle
[Timer]
OnBootSec=5min
OnUnitActiveSec=12min
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now oncontrol-demo-cycle.timer >/dev/null

grep -q '^ANTHROPIC_API_KEY=.\+' "$S" || echo "  ! ANTHROPIC_API_KEY is empty in $S: alerts will work, but the AI will not repair. Add a key, then: cd $BASE/app/deploy/staging && docker compose up -d --force-recreate"
echo
echo "✓ Live demo running. Data: $API/public/demo    First incident in about 5 minutes (then every 12)."
echo "  Pause it: systemctl stop oncontrol-demo-cycle.timer     Resume: systemctl start oncontrol-demo-cycle.timer"
