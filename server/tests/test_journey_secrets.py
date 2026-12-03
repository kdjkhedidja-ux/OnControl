"""Journey values: revealed only for the run, pending repairs use the real value, proposals store the vault
reference (never the typed value); final payment buttons are refused."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x")
from app import browser_worker as bw, journeys

REF = "vault:11111111-2222-4333-8444-555555555555"
sealed = [{"action": "fill", "target": "Email", "value": "test@shop.com"},
          {"action": "fill", "target": "Password", "value": REF},
          {"action": "click", "target": "Log in"}]
calls = []
async def fake_rpc(fn, args):
    calls.append((fn, args))
    return [sealed[0], {**sealed[1], "value": "S3cret!"}, sealed[2]]
bw.db.rpc = fake_rpc

async def main():
    plain = await bw._reveal("chk-1", sealed)
    assert calls == [("journey_steps_revealed", {"p_check": "chk-1"})] and plain[1]["value"] == "S3cret!"
    assert sealed[1]["value"] == REF                          # stored config untouched
    calls.clear()
    assert await bw._reveal("chk-2", [sealed[0], sealed[2]]) == [sealed[0], sealed[2]] and not calls   # nothing sealed: no call
    cfg = {"steps": plain, "_patches": {1: {"action": "fill", "target": "Mot de passe", "value": REF}}}
    bw._reveal_patches(cfg, sealed)
    assert cfg["_patches"][1]["value"] == "S3cret!"           # the repaired step types the real value
    heal = {"index": 1, "old": {"action": "fill", "target": "Password", "value": "S3cret!"},
            "new": {"action": "fill", "target": "Mot de passe", "value": "S3cret!"}, "reason": "renamed"}
    stored = bw._reseal(heal, sealed)
    assert stored["old"]["value"] == REF and stored["new"]["value"] == REF   # the proposal keeps only the reference
asyncio.run(main())

for bad in ["Pay now", "Place order", "Confirm and pay", "Buy now", "Valider la commande", "تأكيد الطلب"]:
    try:
        journeys.validate_steps([{"action": "click", "target": bad}]); assert False, bad
    except ValueError as e:
        assert "never clicks" in str(e)
journeys.validate_steps([{"action": "click", "target": "Proceed to checkout"}, {"action": "expect_text", "text": "Payment methods"}])
print("journey secrets + payment guard ✔")
