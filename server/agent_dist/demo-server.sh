#!/usr/bin/env bash
# OnControl demo server: a tiny nginx + PHP + MariaDB site to test monitoring and AI repairs.
#   curl -sSL __API__/demo.sh | sudo bash
set -euo pipefail
[ "$(id -u)" -ne 0 ] && { echo "Please run as root (sudo)."; exit 1; }
export DEBIAN_FRONTEND=noninteractive
echo "→ Installing nginx, PHP-FPM and MariaDB (2–3 minutes)…"
apt-get update -qq
apt-get install -y -qq nginx php-fpm php-mysql mariadb-server curl python3 >/dev/null
PHPV=$(php -r 'echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;')
mysql -e "CREATE DATABASE IF NOT EXISTS demo; CREATE USER IF NOT EXISTS 'demo'@'localhost' IDENTIFIED BY 'demo'; GRANT ALL ON demo.* TO 'demo'@'localhost'; FLUSH PRIVILEGES;"
mkdir -p /var/www/demo
cat >/var/www/demo/index.php <<'PHP'
<?php header('Content-Type: text/html'); ?><!doctype html><title>OnControl demo</title><h1>OnControl demo site</h1><p>It works.</p>
PHP
cat >/var/www/demo/health.php <<'PHP'
<?php
header('Content-Type: application/json');
try { new PDO('mysql:host=localhost;dbname=demo', 'demo', 'demo'); echo json_encode(['status' => 'ok', 'db' => 'ok']); }
catch (Exception $e) { http_response_code(500); echo json_encode(['status' => 'error', 'db' => 'down']); }
PHP
cat >/etc/nginx/sites-available/demo <<NGX
server {
  listen 80 default_server; root /var/www/demo; index index.php;
  location = /api/health { include fastcgi_params; fastcgi_param SCRIPT_FILENAME /var/www/demo/health.php; fastcgi_pass unix:/run/php/php${PHPV}-fpm.sock; }
  location ~ \.php\$ { include snippets/fastcgi-php.conf; fastcgi_pass unix:/run/php/php${PHPV}-fpm.sock; }
}
NGX
ln -sf /etc/nginx/sites-available/demo /etc/nginx/sites-enabled/demo
rm -f /etc/nginx/sites-enabled/default
if ! nginx -t -q; then echo "✗ nginx configuration test failed"; exit 1; fi
systemctl reload nginx
sleep 1
if ! curl -fsS http://127.0.0.1/api/health >/dev/null; then echo "✗ health endpoint not responding"; exit 1; fi
IP=$(curl -s4 https://api.ipify.org || hostname -I | awk '{print $1}')
echo
echo "✓ Demo site:   http://$IP/"
echo "✓ Health API:  http://$IP/api/health"
echo "Next: in OnControl add the site http://$IP, add an API check for http://$IP/api/health,"
echo "      then press 'Connect a server' and run the command it gives you."
