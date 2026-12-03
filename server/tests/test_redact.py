"""Secrets are masked before anything goes to the AI; diagnostic meaning stays."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import redact

LOG = """Dec 03 php-fpm[811]: PHP Fatal error: Uncaught PDOException: SQLSTATE[HY000] [1045] Access denied for user 'shop'@'localhost' (using password: YES)
DB_PASSWORD=Sup3rS3cret! APP_KEY=base64:abc123def456 STRIPE_SECRET=sk_live_51HxYzAbCdEfGh12345
curl -H "Authorization: Bearer abcdef1234567890xyz" https://api.example.com/v1/orders?api_key=ZZZ999&page=2
mysql://admin:hunter2@db.internal:3306/shop  token: 9f8e7d6c5b4a  session_id=s%3Aabcdef
customer jane.doe@example.com paid with 4242 4242 4242 4242 (order 1234567890123)
eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U
telegram 123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw0 AKIAIOSFODNN7EXAMPLE
-----BEGIN RSA PRIVATE KEY-----
MIIEow...
-----END RSA PRIVATE KEY-----"""
out = redact.text(LOG)
print(out)
for secret in ["Sup3rS3cret", "abc123def456", "sk_live_51Hx", "abcdef1234567890xyz", "ZZZ999", "hunter2", "9f8e7d6c5b4a",
               "s%3Aabcdef", "jane.doe", "4242 4242 4242 4242", "eyJhbGci", "AAHdqTcv", "AKIAIOSFODNN7EXAMPLE", "MIIEow"]:
    assert secret not in out, secret
for keep in ["PDOException", "Access denied", "php-fpm", "page=2", "order 1234567890123", "db.internal:3306/shop"]:
    assert keep in out, keep

body = {"model": "m", "system": "rules", "messages": [
    {"role": "user", "content": "Goal: log in with test@shop.com / password: Demo123"},
    {"role": "assistant", "content": '{"action": "fill", "target": "Password", "value": "Demo123"}'},
    {"role": "user", "content": [{"type": "text", "text": "page says password=Leaked1 for admin@shop.com"}]}]}
p = redact.payload(body, skip_first_user=True)
assert p["messages"][0]["content"] == body["messages"][0]["content"]          # owner's own instructions untouched
assert "Demo123" in p["messages"][1]["content"]                               # AI's own reply untouched
assert "Leaked1" not in p["messages"][2]["content"][0]["text"] and "admin@shop.com" not in p["messages"][2]["content"][0]["text"]
assert "Demo123" not in redact.payload(body)["messages"][0]["content"]
print("redaction ✔")
