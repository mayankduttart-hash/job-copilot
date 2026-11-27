#!/usr/bin/env python3
"""Job Copilot local app.

Serves a browser UI for one job-search workspace: a status board, progress and funnel,
coaching nudges and profile strength. It binds to 127.0.0.1 only, uses the standard
library only, and keeps all data in the workspace folder.

Usage: python3 server.py --workspace "/path/to/workspace" [--port 8765] [--no-open]
"""
import argparse
import csv
import datetime as dt
import json
import mimetypes
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

UI = Path(__file__).resolve().parent / "ui" / "index.html"
TODAY = lambda: dt.date.today()

STATUSES = ["shortlisted", "tailored", "applied", "replied", "interview", "offer",
            "rejected", "withdrawn", "skipped", "near-miss"]
STAGE_RANK = {"shortlisted": 0, "near-miss": 0, "tailored": 1, "applied": 2, "replied": 3,
              "interview": 4, "offer": 5}
EXTRA_COLS = ["source", "applied_date", "updated"]


# ---------------------------------------------------------------- data access
class Workspace:
    def __init__(self, root: Path):
        self.root = root
        self.tracker = root / "tracker.csv"
        self.events = root / "jobs" / "events.csv"
        self.lock = threading.Lock()

    def read_rows(self):
        if not self.tracker.exists():
            return [], []
        with open(self.tracker, newline="") as f:
            r = csv.DictReader(f)
            rows = list(r)
            cols = list(r.fieldnames or [])
        for c in EXTRA_COLS:
            if c not in cols:
                cols.append(c)
        for row in rows:
            for c in cols:
                row.setdefault(c, "")
                if row[c] is None:
                    row[c] = ""
            if not row["source"]:
                row["source"] = infer_source(row.get("job_id", ""), row.get("url", ""))
        return rows, cols

    def write_rows(self, rows, cols):
        tmp = self.tracker.with_suffix(".tmp")
        with open(tmp, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        tmp.replace(self.tracker)

    def read_events(self):
        if not self.events.exists():
            return []
        with open(self.events, newline="") as f:
            return list(csv.DictReader(f))

    def add_event(self, job_id, old, new):
        self.events.parent.mkdir(parents=True, exist_ok=True)
        new_file = not self.events.exists()
        with open(self.events, "a", newline="") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow(["date", "job_id", "from", "to"])
            w.writerow([TODAY().isoformat(), job_id, old, new])

    def set_status(self, job_id, status):
        if status not in STATUSES:
            raise ValueError("unknown status")
        with self.lock:
            rows, cols = self.read_rows()
            for row in rows:
                if row.get("job_id") == job_id:
                    old = row.get("status", "")
                    if old == status:
                        return row
                    row["status"] = status
                    row["updated"] = TODAY().isoformat()
                    if status == "applied" and not row.get("applied_date"):
                        row["applied_date"] = TODAY().isoformat()
                    self.write_rows(rows, cols)
                    self.add_event(job_id, old, status)
                    return row
        raise KeyError("job not found")


def infer_source(job_id, url):
    p = (job_id or "")[:3]
    if p in ("gh-", "lv-", "ab-"):
        return "Company site"
    if "linkedin" in (url or "") or p == "li-":
        return "LinkedIn"
    if any(s in (url or "") for s in ("bayt", "gulftalent", "naukri", "indeed")):
        return "Job board"
    return "Other"


def parse_date(s):
    try:
        return dt.date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def days_since(s):
    d = parse_date(s)
    return (TODAY() - d).days if d else None


# ---------------------------------------------------------------- analytics
def reached(row, stage):
    st = row.get("status", "")
    if st in ("rejected", "withdrawn"):
        # rejected after applying still counts as applied
        return stage == "applied" and bool(row.get("applied_date"))
    return STAGE_RANK.get(st, -1) >= STAGE_RANK[stage]


def build_state(ws: Workspace):
    rows, _ = ws.read_rows()
    events = ws.read_events()
    cfg = read_json(ws.root / "config" / "search.json")
    goal = int(cfg.get("weekly_goal", 10) or 10)

    # attach files + age
    for r in rows:
        r["files"] = list_files(ws.root, r.get("folder", ""))
        r["days_in_stage"] = days_since(r.get("updated") or r.get("date"))
        r["salary"] = r.get("salary_aed_month") or r.get("salary_month") or ""

    active = [r for r in rows if r.get("status") not in ("skipped",)]
    applied = [r for r in rows if reached(r, "applied")]
    replied = [r for r in rows if reached(r, "replied")]
    interviews = [r for r in rows if reached(r, "interview")]
    offers = [r for r in rows if reached(r, "offer")]

    # weekly series (last 8 ISO weeks): found / applied
    monday = TODAY() - dt.timedelta(days=TODAY().weekday())
    weeks = [monday - dt.timedelta(weeks=i) for i in range(7, -1, -1)]

    def week_of(d):
        return d - dt.timedelta(days=d.weekday()) if d else None

    series = []
    for w in weeks:
        series.append({
            "week": w.isoformat(),
            "found": sum(1 for r in rows if week_of(parse_date(r.get("date"))) == w),
            "applied": sum(1 for r in rows if week_of(parse_date(r.get("applied_date"))) == w),
        })
    this_week = series[-1]

    funnel = [
        {"stage": "Applied", "n": len(applied)},
        {"stage": "Replied", "n": len(replied)},
        {"stage": "Interview", "n": len(interviews)},
        {"stage": "Offer", "n": len(offers)},
    ]
    reply_rate = round(100 * len(replied) / len(applied)) if applied else None

    def rate_by(keyfn):
        groups = {}
        for r in applied:
            k = keyfn(r)
            g = groups.setdefault(k, [0, 0])
            g[0] += 1
            g[1] += 1 if reached(r, "replied") else 0
        return [{"group": k, "applied": a, "replied": b,
                 "rate": round(100 * b / a) if a else 0} for k, (a, b) in sorted(groups.items())]

    def band(r):
        try:
            s = int(r.get("score") or 0)
        except ValueError:
            s = 0
        return "85+" if s >= 85 else "75–84" if s >= 75 else "Under 75"

    insights = {"by_source": rate_by(lambda r: r.get("source") or "Other"),
                "by_score": rate_by(band)}

    return {
        "name": profile_name(ws.root),
        "today": TODAY().isoformat(),
        "goal": goal,
        "kpis": {
            "found_week": this_week["found"],
            "applied_week": this_week["applied"],
            "ready": sum(1 for r in rows if r.get("status") == "tailored"),
            "applied_total": len(applied),
            "interviews": len(interviews),
            "offers": len(offers),
            "reply_rate": reply_rate,
            "scored_total": len(rows),
        },
        "series": series,
        "funnel": funnel,
        "insights": insights,
        "coach": coach(rows, applied, replied, reply_rate, this_week, goal, ws.root),
        "coach_note": read_text(ws.root / "jobs" / "coach.md"),
        "profile": profile_strength(ws.root),
        "jobs": active + [r for r in rows if r.get("status") == "skipped"],
        "events": events[-30:],
        "statuses": STATUSES,
    }


def coach(rows, applied, replied, reply_rate, this_week, goal, root):
    tips = []
    for r in rows:
        if r.get("status") == "tailored":
            d = days_since(r.get("updated") or r.get("date")) or 0
            if d >= 2:
                tips.append({"level": "act", "text": f"Apply to {r['company']}: {r['title']}. It's been ready "
                             f"{d} days, and early applicants get more calls.", "job_id": r["job_id"]})
        if r.get("status") == "applied":
            d = days_since(r.get("applied_date")) or 0
            if d >= 7:
                tips.append({"level": "act", "text": f"Follow up with {r['company']}. You applied {d} days ago with no "
                             f"reply. Send the recruiter a short note (draft in notes.md).", "job_id": r["job_id"]})
        if r.get("status") == "interview":
            tips.append({"level": "info", "text": f"Prep for {r['company']}: likely questions are in notes.md.",
                         "job_id": r["job_id"]})
    left = goal - this_week["applied"]
    if left > 0:
        tips.append({"level": "goal", "text": f"{this_week['applied']} of {goal} applications this week. "
                     f"{left} to go to hit your goal."})
    else:
        tips.append({"level": "good", "text": f"Weekly goal hit: {this_week['applied']} applications. Nice work."})
    if len(applied) >= 10 and reply_rate is not None and reply_rate < 10:
        tips.append({"level": "warn", "text": f"Reply rate is {reply_rate}% after {len(applied)} applications. "
                     "Raise min_score, add numbers to your profile, or shift toward the roles that do reply."})
    recent = [r for r in rows if (days_since(r.get("date")) if days_since(r.get("date")) is not None else 99) <= 3]
    if not recent:
        tips.append({"level": "warn", "text": "No new jobs in the last 3 days. Add companies to watch, or "
                     "connect Gmail so your LinkedIn alerts come in."})
    return tips


# ---------------------------------------------------------------- profile strength
def profile_strength(root):
    text = read_text(root / "profile" / "master_profile.md")
    if not text or "Not filled yet" in text:
        return {"score": 0, "items": [{"ok": False, "text": "Profile not set up yet. Ask Claude to \"set up job copilot\"."}]}
    checks = []

    def field(label):
        m = re.search(rf"-\s*{label}:\s*(.*)", text, re.I)
        return bool(m and m.group(1).strip() and "_" not in m.group(1)[:2])

    contact = all(field(x) for x in ("Name", "Email", "Phone", "LinkedIn"))
    checks.append((15, contact, "Contact details complete", "Add the missing name, email, phone or LinkedIn"))

    exp = section(text, "Experience")
    roles = len(re.findall(r"^###\s", exp, re.M))
    bullets = re.findall(r"^\s*-\s+(.+)", exp, re.M)
    checks.append((15, roles >= 1 and len(bullets) >= 6, f"{roles} roles, {len(bullets)} bullets",
                   "Add more achievement bullets per role (aim for 5+)"))

    quant = [b for b in bullets if re.search(r"\d", b)]
    q_ok = len(quant) >= 6
    checks.append((25 if q_ok else round(25 * len(quant) / 6), q_ok,
                   f"{len(quant)} bullets with numbers",
                   f"Only {len(quant)} bullets have numbers. Add results such as %, AED, counts or team size (aim for 6+)"))

    scope = re.search(r"team of|person team|direct reports|led a team|budget", text, re.I)
    checks.append((15, bool(scope), "Management scope stated", "Add team size and budget/P&L (or mark it confidential)"))

    heads = section(text, "Headline options")
    nheads = len(re.findall(r"^\s*-\s+", heads, re.M))
    checks.append((10, nheads >= 3, f"{nheads} headline options", "Add 3+ headline options for different role types"))

    forms = all(re.search(rf"{x}:\s*\*?\*?\w", text, re.I) for x in
                ("Work authori[sz]ation", "Notice period", "Expected salary"))
    checks.append((10, forms, "Application form answers ready", "Add work authorisation, notice period and expected salary"))

    extras = all(section(text, s).strip() for s in ("Skills", "Education"))
    checks.append((10, extras, "Skills and education listed", "Fill in the skills and education sections"))

    # full weight for each passed check, plus partial credit for quantified bullets
    score = sum(w for w, ok, _, _ in checks if ok) + (checks[2][0] if not checks[2][1] else 0)
    items = [{"ok": ok, "text": good if ok else fix} for _, ok, good, fix in checks]
    later = section(text, "Nice to have later")
    for line in re.findall(r"^\s*-\s+(.+)", later, re.M):
        items.append({"ok": False, "text": f"Optional: {line.strip()}"})
    return {"score": min(100, score), "items": items}


def section(text, name):
    m = re.search(rf"^##\s+{re.escape(name)}[^\n]*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


# ---------------------------------------------------------------- helpers
def read_text(p):
    try:
        return Path(p).read_text()
    except OSError:
        return ""


def read_json(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return {}


def profile_name(root):
    m = re.search(r"-\s*Name:\s*(.+)", read_text(root / "profile" / "master_profile.md"))
    return m.group(1).strip() if m and m.group(1).strip() else ""


def list_files(root, folder):
    if not folder:
        return []
    d = (root / folder).resolve()
    if not d.is_dir() or root.resolve() not in d.parents:
        return []
    out = []
    for p in sorted(d.iterdir()):
        if p.suffix.lower() in (".pdf", ".md"):
            label = ("CV" if "_cv_" in p.name.lower() else
                     "Cover letter" if "cover" in p.name.lower() else
                     "Notes" if p.name == "notes.md" else p.stem)
            out.append({"label": label, "path": str(p.relative_to(root))})
    return out


# ---------------------------------------------------------------- http
def make_handler(ws: Workspace, port: int):
    allowed_origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                return self.send(200, UI.read_bytes(), "text/html; charset=utf-8")
            if path == "/api/state":
                return self.send(200, json.dumps(build_state(ws)))
            if path.startswith("/files/"):
                rel = unquote(path[len("/files/"):])
                p = (ws.root / rel).resolve()
                apps = (ws.root / "applications").resolve()
                if apps in p.parents and p.is_file():
                    ctype = mimetypes.guess_type(p.name)[0] or "text/plain; charset=utf-8"
                    if p.suffix == ".md":
                        ctype = "text/plain; charset=utf-8"
                    return self.send(200, p.read_bytes(), ctype)
                return self.send(404, '{"error":"not found"}')
            return self.send(404, '{"error":"not found"}')

        def do_POST(self):
            if self.headers.get("Origin") not in allowed_origins:
                return self.send(403, '{"error":"forbidden"}')
            if urlparse(self.path).path != "/api/status":
                return self.send(404, '{"error":"not found"}')
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}")
                ws.set_status(str(body["job_id"]), str(body["status"]))
                return self.send(200, json.dumps(build_state(ws)))
            except (KeyError, ValueError) as e:
                return self.send(400, json.dumps({"error": str(e)}))

    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=".")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    root = Path(a.workspace).expanduser().resolve()
    if not (root / "tracker.csv").exists():
        sys.exit(f"No tracker.csv in {root}. Run /setup in Claude first.")
    ws = Workspace(root)
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(ws, a.port))
    except OSError:
        url = f"http://127.0.0.1:{a.port}"
        print(f"Job Copilot already running at {url}")
        if not a.no_open:
            webbrowser.open(url)
        return
    url = f"http://127.0.0.1:{a.port}"
    print(f"Job Copilot running at {url} (Ctrl+C to stop)")
    if not a.no_open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
