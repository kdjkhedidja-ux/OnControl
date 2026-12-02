import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F
from app import journeys, config
p = journeys._Outline(); p.feed("<h1>Shop</h1><a href=/c>Add to cart</a><label>Email</label><input type=email placeholder='you@x.com' name=email><input type=hidden name=csrf><button>Checkout</button>")
print("outline:", p.items); assert "a: Add to cart" in p.items and not any("csrf" in i for i in p.items)
async def no_outline(url): return "button: Checkout"
journeys.page_outline = no_outline
config.ANTHROPIC_API_KEY = "k"
class R:
    def raise_for_status(self): pass
    def json(self): return {"content": [{"type": "thinking", "thinking": "..."}, {"type": "text", "text": json.dumps({"steps": [{"action": "click", "target": "Add to cart"}, {"action": "click", "target": "Checkout"}, {"action": "expect_text", "text": "Order confirmed"}]})}]}
class C:
    def __init__(self, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): pass
    async def post(self, *a, **k): return R()
journeys.httpx.AsyncClient = C
c = F.c
assert c.post("/sites/site-1/journeys/draft", json={"url": "https://shop.example.com", "description": "add to cart and checkout"}, headers={"Authorization": "Bearer bad"}).status_code == 401
r = c.post("/sites/site-1/journeys/draft", json={"url": "https://shop.example.com", "description": "add to cart and checkout"}, headers={"Authorization": "Bearer good"})
print(r.status_code, r.json()["readable"]); assert r.status_code == 200 and len(r.json()["steps"]) == 3
print("draft ✔")
