#!/usr/bin/env bash
# OnControl STAGING on this server: self-hosted Supabase + OnControl API + browser worker, behind nginx/TLS.
#
#   sudo bash deploy/staging/setup.sh            (from a clone of the repository; safe to run again)
#
# Uses:  https://staging-api.oncontrol.app  (API)   https://staging-db.oncontrol.app (Supabase)
#        https://staging.oncontrol.app      (web, a Vercel preview of the 'staging' branch)
# Secrets are generated HERE and stay on this server (/opt/oncontrol-staging, root only). Nothing is sent anywhere.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

BASE=/opt/oncontrol-staging
APP="$BASE/app"
SB="$BASE/supabase"
SB_REF="self-hosted/v0.8.6"                 # pinned Supabase self-hosting release
# the same remote as the checkout this script runs from (works for a private repo with a deploy key)
REPO="$(git -C "$(dirname "$0")" remote get-url origin 2>/dev/null || echo https://github.com/kdjkhedidja-ux/OnControl.git)"
BRANCH="${STAGING_BRANCH:-staging}"
WEB="https://staging.oncontrol.app"
API_HOST="staging-api.oncontrol.app"
DB_HOST="staging-db.oncontrol.app"
SELF_IP="$(curl -fsS4 https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')"

step() { echo; echo "→ $*"; }
die()  { echo "✗ $*" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || die "run with sudo"
grep -q "Ubuntu" /etc/os-release || echo "  (warning: written for Ubuntu 24.04)"

step "Swap (Chromium + Postgres on a 4 GB server)"
if ! swapon --show | grep -q .; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap -q /swapfile && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

step "Packages: git, nginx, certbot, Docker"
apt-get update -qq
apt-get install -y -qq git curl jq openssl ca-certificates nginx certbot python3-certbot-nginx apparmor-utils >/dev/null
command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh >/dev/null
systemctl enable --now docker >/dev/null

step "OnControl code ($BRANCH)"
mkdir -p "$BASE" && chmod 700 "$BASE"
if [ -d "$APP/.git" ]; then
  git -C "$APP" fetch -q origin "$BRANCH" && git -C "$APP" checkout -q "$BRANCH" && git -C "$APP" reset -q --hard "origin/$BRANCH"
else
  git clone -q --branch "$BRANCH" "$REPO" "$APP" 2>/dev/null || { git clone -q "$REPO" "$APP"; BRANCH=main; }
fi
echo "  $(git -C "$APP" log --oneline -1)"

step "Supabase (self-hosted, $SB_REF)"
set_env() {  # set_env FILE KEY VALUE — replace or append, value kept literal
  local f="$1" k="$2" v="$3"
  if grep -q "^$k=" "$f"; then
    python3 - "$f" "$k" "$v" <<'PY'
import sys; f, k, v = sys.argv[1:]
lines = open(f).read().split("\n")
open(f, "w").write("\n".join(f"{k}={v}" if l.startswith(k + "=") else l for l in lines))
PY
  else echo "$k=$v" >> "$f"; fi
}
if [ ! -f "$SB/.env" ]; then
  curl -fsSL "https://raw.githubusercontent.com/supabase/supabase/$SB_REF/docker/setup.sh" -o "$BASE/supabase-setup.sh"
  (cd "$BASE" && sh supabase-setup.sh -y --skip-deps --ref "$SB_REF" --project-dir supabase)
fi
E="$SB/.env"
set_env "$E" SUPABASE_PUBLIC_URL "https://$DB_HOST"
set_env "$E" API_EXTERNAL_URL "https://$DB_HOST/auth/v1"
set_env "$E" SITE_URL "$WEB"
set_env "$E" ADDITIONAL_REDIRECT_URLS "$WEB/**,http://localhost:3000/**"
set_env "$E" ENABLE_EMAIL_AUTOCONFIRM "true"      # staging: no confirmation e-mail needed to sign in
set_env "$E" ENABLE_ANONYMOUS_USERS "false"
set_env "$E" API_GW_HTTP_PORT "127.0.0.1:8000"    # only nginx on this host reaches Supabase
chmod 600 "$E"
# Only what OnControl uses: database, auth, REST, storage (+ its image proxy) and the API gateway.
# Studio, realtime, edge functions, the pooler and analytics are not started.
(cd "$SB" && docker compose up -d db auth rest storage api-gw)

step "Waiting for Supabase to be ready"
PGPW="$(grep '^POSTGRES_PASSWORD=' "$E" | cut -d= -f2-)"
psql_sb() { docker exec -i -e PGPASSWORD="$PGPW" supabase-db psql -h 127.0.0.1 -U postgres -d postgres -v ON_ERROR_STOP=1 -q "$@"; }
for i in $(seq 1 90); do
  if psql_sb -tAc "select 1 from pg_tables where schemaname='storage' and tablename='buckets'" 2>/dev/null | grep -q 1 \
     && psql_sb -tAc "select 1 from pg_tables where schemaname='auth' and tablename='users'" 2>/dev/null | grep -q 1; then
    break; fi
  [ "$i" = 90 ] && die "Supabase did not become ready (docker compose -f $SB/docker-compose.yml logs db auth storage)"
  sleep 4
done

step "OnControl database migrations"
psql_sb -c "create schema if not exists staging_meta; create table if not exists staging_meta.migrations(name text primary key, applied_at timestamptz not null default now()); revoke all on schema staging_meta from public;"
for f in "$APP"/supabase/migrations/*.sql; do
  n="$(basename "$f")"
  if psql_sb -tAc "select 1 from staging_meta.migrations where name='$n'" | grep -q 1; then continue; fi
  echo "  applying $n"
  { echo "begin;"; cat "$f"; echo; echo "insert into staging_meta.migrations(name) values ('$n');"; echo "commit;"; } | psql_sb -f - >/dev/null \
    || die "migration $n failed"
done

step "OnControl configuration ($BASE/staging.env)"
SVC_KEY="$(grep '^SERVICE_ROLE_KEY=' "$E" | cut -d= -f2-)"
ANON_KEY="$(grep '^ANON_KEY=' "$E" | cut -d= -f2-)"
S="$BASE/staging.env"
if [ ! -f "$S" ]; then
  cat > "$S" <<ENV
# OnControl STAGING. Keys you may add (optional): AI repairs, e-mail alerts, Stripe TEST mode.
ANTHROPIC_API_KEY=
RESEND_API_KEY=
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
# Never set TELEGRAM_BOT_TOKEN here: the production bot's webhook would move to staging.
TELEGRAM_BOT_TOKEN=
ALERT_FROM=OnControl Staging <alerts@oncontrol.app>
ENV
fi
set_env "$S" SUPABASE_URL "https://$DB_HOST"
set_env "$S" SUPABASE_SECRET_KEY "$SVC_KEY"
set_env "$S" PUBLIC_API_URL "https://$API_HOST"
set_env "$S" APP_URL "$WEB"
set_env "$S" ENABLE_SCHEDULER "1"
chmod 600 "$S"

step "AppArmor profile for Chromium's sandbox (user namespaces)"
cat > /etc/apparmor.d/oncontrol-chromium <<'AA'
abi <abi/4.0>,
include <tunables/global>
# Lets the containerised Chromium create the user namespaces its sandbox needs (Ubuntu 24.04 restricts them).
profile oncontrol-chromium flags=(unconfined) {
  userns,
}
AA
apparmor_parser -r /etc/apparmor.d/oncontrol-chromium

step "nginx + TLS"
cat > /etc/nginx/sites-available/oncontrol-staging <<NGX
server {
  listen 80; server_name $API_HOST;
  client_max_body_size 2m;
  location / { proxy_pass http://127.0.0.1:8081; proxy_set_header Host \$host;
               proxy_set_header X-Forwarded-For \$remote_addr; proxy_set_header X-Forwarded-Proto \$scheme; }
}
server {
  listen 80; server_name $DB_HOST;
  client_max_body_size 20m;
  location / { proxy_pass http://127.0.0.1:8000; proxy_set_header Host \$host;
               proxy_set_header X-Forwarded-For \$remote_addr; proxy_set_header X-Forwarded-Proto \$scheme; }
}
NGX
ln -sf /etc/nginx/sites-available/oncontrol-staging /etc/nginx/sites-enabled/oncontrol-staging
nginx -t -q && systemctl reload nginx
need_cert=()
for h in "$API_HOST" "$DB_HOST"; do
  if [ "$(getent ahostsv4 "$h" | awk 'NR==1{print $1}')" = "$SELF_IP" ]; then need_cert+=(-d "$h")
  else echo "  ! DNS for $h does not point to $SELF_IP yet — TLS skipped; run this script again later"; fi
done
if [ ${#need_cert[@]} -gt 0 ]; then
  certbot --nginx -n --agree-tos --register-unsafely-without-email --redirect "${need_cert[@]}" >/dev/null \
    && echo "  TLS ok: ${need_cert[*]}"
fi

step "OnControl API + browser worker (build and start)"
(cd "$APP/deploy/staging" && docker compose up -d --build)
sleep 15
curl -fsS http://127.0.0.1:8081/health >/dev/null && echo "  API health ok" || echo "  ! API not healthy yet: docker compose -f $APP/deploy/staging/docker-compose.yml logs api"
if docker logs oncontrol-staging-browser-1 2>&1 | grep -q "sandbox: ON"; then echo "  browser worker: Chromium sandbox ON"
else echo "  ! browser worker: check 'docker logs oncontrol-staging-browser-1' (it refuses to run without the sandbox)"; fi

echo
echo "✓ Staging is set up."
echo "  API:       https://$API_HOST/health"
echo "  Supabase:  https://$DB_HOST"
echo "  Web:       $WEB  (Vercel, branch '$BRANCH')"
echo
echo "  Public values for the staging website (safe to share — they are public keys):"
echo "    NEXT_PUBLIC_SUPABASE_URL=https://$DB_HOST"
echo "    NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=$ANON_KEY"
echo "    NEXT_PUBLIC_API_URL=https://$API_HOST"
echo "  Secrets (keep on this server only): $E and $S"
