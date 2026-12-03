<?php require __DIR__ . '/_db.php'; session_start(); page_top('Checkout'); ?>
<h1>Checkout</h1>
<p>This is where a real store would take payment. Journeys monitored by OnControl stop here: they never pay.</p>
<form onsubmit="return false"><p><input placeholder="Card number" autocomplete="cc-number" disabled></p>
<p><button disabled>Pay (disabled in this demo)</button></p></form>
