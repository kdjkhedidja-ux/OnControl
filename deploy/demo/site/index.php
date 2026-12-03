<?php require __DIR__ . '/_db.php';
$products = db()->query('SELECT id, name, price FROM products ORDER BY id')->fetchAll(PDO::FETCH_ASSOC);
page_top('Products'); ?>
<h1>Products</h1>
<div class="grid">
<?php foreach ($products as $p): ?>
  <div class="card"><h3><?= htmlspecialchars($p['name']) ?></h3><p><?= number_format($p['price'], 2) ?> €</p>
  <form method="post" action="/cart.php"><input type="hidden" name="id" value="<?= (int)$p['id'] ?>"><button>Add to cart</button></form></div>
<?php endforeach; ?>
</div>
