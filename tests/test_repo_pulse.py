import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import datetime, timezone
import repo_pulse as rp

NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)

def fake_get(path, token=None):
    if path.startswith("/users/"):
        return [
            {"name": "good", "html_url": "u/good", "default_branch": "main", "description": "d",
             "topics": ["x"], "license": {"key": "mit"}, "pushed_at": "2026-12-01T00:00:00Z"},
            {"name": "bare", "html_url": "u/bare", "default_branch": "main", "description": None,
             "topics": [], "license": None, "pushed_at": "2025-01-01T00:00:00Z"},
            {"name": "forked", "fork": True, "default_branch": "main"},
        ]
    if "/git/trees/" in path:
        if "/good/" in path:
            return {"tree": [{"path": "README.md"}, {"path": "tests/test_a.py"}, {"path": ".github/workflows/ci.yml"}]}
        return {"tree": [{"path": "main.py"}]}
    if "/contents/" in path:
        return {"size": 900}
    raise AssertionError(path)

def test_scores():
    r = rp.build_report("u", get=fake_get, now=NOW)
    assert r["count"] == 2
    assert r["repos"][0]["name"] == "good" and r["repos"][0]["score"] == 100
    assert r["repos"][1]["score"] == 0
    assert "Has tests" in r["repos"][1]["missing"]

def test_badge_and_html():
    r = rp.build_report("u", get=fake_get, now=NOW)
    assert rp.badge(r)["message"] == "50/100"
    assert "<table>" in rp.render_html(r)

def test_days_since():
    assert rp.days_since("2026-12-01T00:00:00Z", NOW) == 9
