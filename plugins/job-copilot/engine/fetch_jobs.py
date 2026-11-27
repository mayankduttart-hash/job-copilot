#!/usr/bin/env python3
"""Fetch open jobs from public ATS job-board APIs (Greenhouse, Lever, Ashby).

These endpoints are public and meant for job listings, so no scraping or login
is involved. Companies to watch are listed in config/companies.csv:

    ats,slug,company
    greenhouse,stripe,Stripe
    lever,netflix,Netflix
    ashby,linear,Linear

The slug is the board name in the company's careers URL, e.g.
boards.greenhouse.io/<slug>, jobs.lever.co/<slug>, jobs.ashbyhq.com/<slug>.

Output: jobs/inbox/<date>.json, which holds jobs whose title matches the keywords in
config/search.json and that aren't already in jobs/seen.json.

Usage: python3 fetch_jobs.py --workspace <folder> [--all]   (--all ignores seen.json)
"""
import csv
import datetime as dt
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

def _workspace():
    if "--workspace" in sys.argv:
        return Path(sys.argv[sys.argv.index("--workspace") + 1]).expanduser().resolve()
    return Path.cwd()


ROOT = _workspace()
UA = {"User-Agent": "job-copilot/1.0"}


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def strip_html(s):
    s = html.unescape(s or "")
    s = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\n\s*\n+", "\n\n", s).strip()


def greenhouse(slug, company):
    data = get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    for j in data.get("jobs", []):
        yield {
            "id": f"gh-{slug}-{j['id']}",
            "company": company,
            "title": j.get("title", ""),
            "location": (j.get("location") or {}).get("name", ""),
            "url": j.get("absolute_url", ""),
            "posted": j.get("updated_at", ""),
            "description": strip_html(j.get("content", "")),
            "source": "greenhouse",
        }


def lever(slug, company):
    data = get_json(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    for j in data:
        cats = j.get("categories") or {}
        lists = "\n\n".join(
            f"{l.get('text','')}\n{strip_html(l.get('content',''))}" for l in j.get("lists", [])
        )
        yield {
            "id": f"lv-{slug}-{j['id']}",
            "company": company,
            "title": j.get("text", ""),
            "location": cats.get("location", ""),
            "url": j.get("hostedUrl", ""),
            "posted": dt.datetime.fromtimestamp(j.get("createdAt", 0) / 1000).isoformat(),
            "description": (j.get("descriptionPlain") or "") + "\n\n" + lists,
            "source": "lever",
        }


def ashby(slug, company):
    data = get_json(
        f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
    )
    for j in data.get("jobs", []):
        yield {
            "id": f"ab-{slug}-{j.get('id')}",
            "company": company,
            "title": j.get("title", ""),
            "location": j.get("location", ""),
            "url": j.get("jobUrl", ""),
            "posted": j.get("publishedAt", ""),
            "description": j.get("descriptionPlain") or strip_html(j.get("descriptionHtml", "")),
            "compensation": (j.get("compensation") or {}).get("compensationTierSummary", ""),
            "source": "ashby",
        }


FETCHERS = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby}


def matches(job, search):
    title = job["title"].lower()
    loc = job["location"].lower()
    inc = [k.lower() for k in search.get("title_include", [])]
    exc = [k.lower() for k in search.get("title_exclude", [])]
    locs = [k.lower() for k in search.get("locations", [])]
    if inc and not any(k in title for k in inc):
        return False
    if any(k in title for k in exc):
        return False
    if locs and not any(k in loc for k in locs):
        return False
    return True


def main():
    ignore_seen = "--all" in sys.argv
    search = json.loads((ROOT / "config/search.json").read_text())
    seen_path = ROOT / "jobs/seen.json"
    seen = set(json.loads(seen_path.read_text())) if seen_path.exists() else set()

    found, errors = [], []
    with open(ROOT / "config/companies.csv", newline="") as f:
        for row in csv.DictReader(f):
            ats = (row.get("ats") or "").strip().lower()
            slug = (row.get("slug") or "").strip()
            if not ats or ats.startswith("#") or ats not in FETCHERS:
                continue
            try:
                for job in FETCHERS[ats](slug, row.get("company") or slug):
                    if matches(job, search) and (ignore_seen or job["id"] not in seen):
                        found.append(job)
            except Exception as e:  # one bad board shouldn't stop the run
                errors.append(f"{ats}/{slug}: {e}")

    out_dir = ROOT / "jobs/inbox"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{dt.date.today().isoformat()}.json"
    existing = json.loads(out.read_text()) if out.exists() else []
    ids = {j["id"] for j in existing}
    merged = existing + [j for j in found if j["id"] not in ids]
    out.write_text(json.dumps(merged, indent=2))

    seen.update(j["id"] for j in found)
    seen_path.write_text(json.dumps(sorted(seen)))

    print(f"{len(found)} new matching jobs -> {out.relative_to(ROOT)}")
    for e in errors:
        print("WARN", e)


if __name__ == "__main__":
    main()
