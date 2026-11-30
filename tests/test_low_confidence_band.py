from pr_audit.audit import run_audit
from pr_audit.schemas import Hunk, PRBundle


def _bundle(ask):
    h = [Hunk(id="a.py:1-3", file="a.py", start=1, end=3, added=["def login(user, pw):", "    return True"], text="+def login(user, pw):\n+    return True")]
    return PRBundle(source="t", title="t", ask=ask, hunks=h)


def test_low_confidence_band_is_not_a_clean_verdict():
    ask = "- add a login function\n- run pytest to verify\n- CI must be green\n- all tests pass\n"
    a = run_audit(_bundle(ask), lambda pairs: [0.9 for _ in pairs], None)
    assert a.low_confidence and a.rank is not None
    assert "matches the ask" not in a.band and "low confidence" in a.band and "verified" in a.band
