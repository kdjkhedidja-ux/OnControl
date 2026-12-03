<?php
header('Content-Type: application/json');
if (file_exists('/var/lib/oncontrol-demo/slow')) { sleep(6); }   // "oc-demo break slow"
try {
    require __DIR__ . '/../_db.php';
    $n = (int)db()->query('SELECT COUNT(*) FROM products')->fetchColumn();
    echo json_encode(['status' => 'ok', 'db' => 'ok', 'products' => $n]);
} catch (Throwable $e) {
    http_response_code(503);
    echo json_encode(['status' => 'error', 'db' => 'down']);
}
