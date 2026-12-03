#!/usr/bin/env bash
# OnControl CUSTOMER DEMO on this server: the "Atlas Supply" demo store at https://demo.oncontrol.app,
# plus 'oc-demo' to break it on purpose in front of a customer and watch OnControl alert and repair it.
#
#   sudo bash deploy/demo/setup.sh        (from a clone of the repository; safe to run again)
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
HERE="$(cd "$(dirname "$0")" && pwd)"
SITE=/var/www/oncontrol-demo
HOST=demo.oncontrol.app
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 1; }
step() { echo; echo "→ $*"; }

step "nginx, PHP-FPM, MariaDB"
apt-get update -qq
apt-get install -y -qq nginx php-fpm php-mysql mariadb-server curl certbot python3-certbot-nginx >/dev/null
PHPV=$(php -r 'echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;')
systemctl enable --now mariadb "php$PHPV-fpm" >/dev/null

step "Demo data"
mysql <<'SQL'
CREATE DATABASE IF NOT EXISTS demo CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'demo'@'localhost' IDENTIFIED BY 'demo';
GRANT SELECT ON demo.* TO 'demo'@'localhost';
FLUSH PRIVILEGES;
USE demo;
CREATE TABLE IF NOT EXISTS products (id INT PRIMARY KEY, name VARCHAR(80) NOT NULL, price DECIMAL(8,2) NOT NULL);
CREATE TABLE IF NOT EXISTS customers (id INT PRIMARY KEY, email VARCHAR(120) UNIQUE, name VARCHAR(80), password_hash VARCHAR(255));
INSERT IGNORE INTO products VALUES (1,'Trail backpack 28L',89.00),(2,'Insulated bottle',24.50),(3,'Headlamp 400lm',39.90),(4,'Merino beanie',29.00);
SQL
HASH=$(php -r 'echo password_hash("demo1234", PASSWORD_DEFAULT);')
mysql demo -e "INSERT IGNORE INTO customers VALUES (1,'demo@atlas.test','Demo customer','$HASH');"

step "Site files"
mkdir -p "$SITE/.pristine" /var/lib/oncontrol-demo
cp -r "$HERE/site/." "$SITE/"
cp "$HERE/site/index.php" "$SITE/.pristine/index.php"
chown -R root:root "$SITE"; chmod -R a+rX "$SITE"
install -m 755 "$HERE/oc-demo" /usr/local/bin/oc-demo

step "nginx site ($HOST, also the server's IP)"
cat > /etc/nginx/sites-available/oncontrol-demo <<NGX
server {
  listen 80 default_server; server_name $HOST _;
  root $SITE; index index.php;
  location ~ /(\.|_db\.php|broken\.php) { deny all; }
  location = /api/health { include fastcgi_params; fastcgi_param SCRIPT_FILENAME $SITE/api/health.php; fastcgi_pass unix:/run/php/php$PHPV-fpm.sock; }
  location ~ \.php\$ { include snippets/fastcgi-php.conf; fastcgi_pass unix:/run/php/php$PHPV-fpm.sock; }
}
NGX
ln -sf /etc/nginx/sites-available/oncontrol-demo /etc/nginx/sites-enabled/oncontrol-demo
rm -f /etc/nginx/sites-enabled/demo /etc/nginx/sites-enabled/default    # the earlier test site
nginx -t -q && systemctl reload nginx
SELF_IP="$(curl -fsS4 https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')"
if [ "$(getent ahostsv4 "$HOST" | awk 'NR==1{print $1}')" = "$SELF_IP" ]; then
  certbot --nginx -n --agree-tos --register-unsafely-without-email --redirect -d "$HOST" >/dev/null && echo "  TLS ok"
else
  echo "  ! DNS for $HOST does not point to $SELF_IP yet — TLS skipped; run this script again later"
fi

step "Repair actions OnControl may run on this server"
mkdir -p /etc/oncontrol
python3 - <<'PY'
import json, os
p = "/etc/oncontrol/actions.json"
a = json.load(open(p)) if os.path.exists(p) else {}
a.update({
    "restart_php_fpm": "systemctl restart 'php*-fpm'",
    "restart_mysql": "systemctl restart mariadb",
    "restore_demo_site": "/usr/local/bin/oc-demo restore",
    "clean_demo_fill": "rm -f /var/tmp/oncontrol-demo-fill",
})
json.dump(a, open(p, "w"), indent=2)
PY
chown root:root /etc/oncontrol/actions.json; chmod 644 /etc/oncontrol/actions.json

curl -fsS --resolve "$HOST:443:127.0.0.1" "https://$HOST/api/health" 2>/dev/null || curl -fsS -H "Host: $HOST" http://127.0.0.1/api/health; echo
echo
echo "✓ Demo store: https://$HOST   (account demo@atlas.test / demo1234)"
echo "  Health API: https://$HOST/api/health"
echo "  Break it:   sudo oc-demo break php|db|page|slow|disk     Status: sudo oc-demo status     Fix by hand: sudo oc-demo fix"
