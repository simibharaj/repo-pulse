"""repo-pulse: score a GitHub user's public repos using the GitHub REST API.

Usage:
    python repo_pulse.py USER [--out DIR]
Set GITHUB_TOKEN for higher rate limits (optional).
Writes DIR/report.json, DIR/index.html and DIR/badge.json (shields.io endpoint).
"""
import argparse
import html
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API = "https://api.github.com"

# (key, label, points)
CHECKS = [
    ("description", "Has a description", 10),
    ("topics", "Has topics", 10),
    ("license", "Has a license", 10),
    ("readme", "Has a substantial README", 20),
    ("tests", "Has tests", 20),
    ("ci", "Has CI workflow", 15),
    ("recent", "Pushed in last 90 days", 15),
]


def fetch(path, token=None):
    req = urllib.request.Request(API + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "repo-pulse")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def days_since(iso, now=None):
    now = now or datetime.now(timezone.utc)
    then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (now - then).days


def tree_paths(tree):
    return [t["path"] for t in tree.get("tree", [])]


def score_repo(repo, paths, readme_size, now=None):
    lower = [p.lower() for p in paths]
    results = {
        "description": bool(repo.get("description")),
        "topics": bool(repo.get("topics")),
        "license": bool(repo.get("license")),
        "readme": readme_size >= 500,
        "tests": any(
            p.startswith(("test/", "tests/", "__tests__/")) or "/test" in p
            or p.split("/")[-1].startswith("test_") or p.endswith((".test.js", ".test.ts", "_test.go", ".spec.js", ".spec.ts"))
            for p in lower
        ),
        "ci": any(p.startswith(".github/workflows/") for p in lower),
        "recent": days_since(repo["pushed_at"], now) <= 90 if repo.get("pushed_at") else False,
    }
    total = sum(pts for key, _, pts in CHECKS if results[key])
    return {
        "name": repo["name"],
        "url": repo["html_url"],
        "score": total,
        "checks": results,
        "missing": [label for key, label, _ in CHECKS if not results[key]],
    }


def build_report(user, token=None, get=fetch, now=None):
    repos = get(f"/users/{user}/repos?per_page=100&type=owner&sort=pushed", token)
    out = []
    for repo in repos:
        if repo.get("fork") or repo.get("archived"):
            continue
        name = repo["name"]
        try:
            tree = get(f"/repos/{user}/{name}/git/trees/{repo['default_branch']}?recursive=1", token)
            paths = tree_paths(tree)
        except Exception:
            paths = []  # empty repo or no access
        readme = next((p for p in paths if p.lower() in ("readme.md", "readme")), None)
        size = 0
        if readme:
            try:
                size = get(f"/repos/{user}/{name}/contents/{readme}", token).get("size", 0)
            except Exception:
                size = 0
        out.append(score_repo(repo, paths, size, now))
    out.sort(key=lambda r: (-r["score"], r["name"]))
    avg = round(sum(r["score"] for r in out) / len(out)) if out else 0
    return {"user": user, "average": avg, "count": len(out), "repos": out}


def render_html(report):
    rows = []
    for r in report["repos"]:
        miss = ", ".join(r["missing"]) or "Nothing, fully covered"
        rows.append(
            f"<tr><td><a href='{html.escape(r['url'])}'>{html.escape(r['name'])}</a></td>"
            f"<td>{r['score']}</td><td>{html.escape(miss)}</td></tr>"
        )
    return (
        "<!doctype html><meta charset='utf-8'><title>repo-pulse</title>"
        "<style>body{font:16px system-ui;max-width:860px;margin:2rem auto;padding:0 1rem}"
        "td,th{padding:.4rem .6rem;border-bottom:1px solid #ddd;text-align:left}</style>"
        f"<h1>repo-pulse: {html.escape(report['user'])}</h1>"
        f"<p>{report['count']} repos, average score <b>{report['average']}/100</b></p>"
        "<table><tr><th>Repo</th><th>Score</th><th>Gaps</th></tr>" + "".join(rows) + "</table>"
    )


def badge(report):
    avg = report["average"]
    color = "brightgreen" if avg >= 80 else "yellow" if avg >= 50 else "orange"
    return {"schemaVersion": 1, "label": "repo-pulse", "message": f"{avg}/100", "color": color}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("user")
    ap.add_argument("--out", default="site")
    a = ap.parse_args(argv)
    report = build_report(a.user, os.environ.get("GITHUB_TOKEN"))
    os.makedirs(a.out, exist_ok=True)
    for name, data in (("report.json", json.dumps(report, indent=2)),
                       ("index.html", render_html(report)),
                       ("badge.json", json.dumps(badge(report)))):
        with open(os.path.join(a.out, name), "w") as f:
            f.write(data)
    print(f"{report['user']}: {report['count']} repos, average {report['average']}/100")
    return 0


if __name__ == "__main__":
    sys.exit(main())
