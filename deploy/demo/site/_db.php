<?php
// Demo data lives in MariaDB, so stopping the database really breaks the site (that is the point of the demo).
function db() {
    static $pdo = null;
    if ($pdo === null) {
        $pdo = new PDO('mysql:host=localhost;dbname=demo;charset=utf8mb4', 'demo', getenv('DEMO_DB_PASSWORD') ?: 'demo',
                       [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_TIMEOUT => 3]);
    }
    return $pdo;
}
function page_top($title) {
    echo '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">';
    echo '<title>' . htmlspecialchars($title) . ' · Atlas Supply (demo)</title>';
    echo '<style>body{font:16px system-ui,sans-serif;max-width:760px;margin:0 auto;padding:24px;color:#1b1b1b}'
       . 'header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #ddd;padding-bottom:12px}'
       . 'a{color:#0b57d0}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px;margin-top:20px}'
       . '.card{border:1px solid #ddd;border-radius:10px;padding:16px}.note{background:#fff7e0;border:1px solid #f0d98a;padding:10px 14px;border-radius:8px}'
       . 'button,input{font:inherit;padding:8px 12px}</style>';
    echo '<header><a href="/"><strong>Atlas Supply</strong></a><nav><a href="/">Products</a> · <a href="/cart.php">Cart</a> · <a href="/login.php">Sign in</a></nav></header>';
    echo '<p class="note">Demonstration store monitored by OnControl. Nothing here is for sale and no payment is ever taken.</p>';
}
