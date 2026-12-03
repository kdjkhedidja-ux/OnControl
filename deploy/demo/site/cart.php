<?php require __DIR__ . '/_db.php'; session_start();
$_SESSION['cart'] = $_SESSION['cart'] ?? [];
if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['id'])) { $_SESSION['cart'][] = (int)$_POST['id']; header('Location: /cart.php'); exit; }
$items = [];
if ($_SESSION['cart']) {
    $in = implode(',', array_map('intval', $_SESSION['cart']));
    $items = db()->query("SELECT name, price FROM products WHERE id IN ($in)")->fetchAll(PDO::FETCH_ASSOC);
}
page_top('Cart'); ?>
<h1>Cart</h1>
<?php if (!$items): ?><p>Your cart is empty.</p><?php else: ?>
<ul><?php foreach ($items as $i): ?><li><?= htmlspecialchars($i['name']) ?> — <?= number_format($i['price'], 2) ?> €</li><?php endforeach; ?></ul>
<p><a href="/checkout.php">Go to checkout</a></p><?php endif; ?>
