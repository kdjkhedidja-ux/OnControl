<?php require __DIR__ . '/_db.php'; session_start();
$error = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $q = db()->prepare('SELECT id, name, password_hash FROM customers WHERE email = ?');
    $q->execute([$_POST['email'] ?? '']);
    $u = $q->fetch(PDO::FETCH_ASSOC);
    if ($u && password_verify($_POST['password'] ?? '', $u['password_hash'])) { $_SESSION['user'] = $u['name']; header('Location: /account.php'); exit; }
    $error = 'Wrong e-mail or password.';
}
page_top('Sign in'); ?>
<h1>Sign in</h1>
<?php if ($error): ?><p style="color:#b00020"><?= $error ?></p><?php endif; ?>
<form method="post"><p><input name="email" placeholder="Email" autocomplete="username"></p>
<p><input name="password" type="password" placeholder="Password" autocomplete="current-password"></p><p><button>Sign in</button></p></form>
<p>Demo account: <code>demo@atlas.test</code> / <code>demo1234</code></p>
