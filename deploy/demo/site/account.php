<?php require __DIR__ . '/_db.php'; session_start();
if (empty($_SESSION['user'])) { header('Location: /login.php'); exit; }
page_top('Your account'); ?>
<h1>Welcome back, <?= htmlspecialchars($_SESSION['user']) ?></h1>
<p>Your orders: none yet. <a href="/">Continue shopping</a></p>
