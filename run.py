#!/usr/bin/env python3
"""
Cookie audit runner.

  python3 run.py prove  --out runs/proof        # prove the isolation boundary works
  python3 run.py audit  --sites sites.csv --out runs/2026-11-18 --limit 20
  python3 run.py selftest --url https://example.co.uk

`prove` must pass before any `audit` run is treated as valid data.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from harness import (
    EXPECTED_TZ,
    SETTLE_MS,
    EnvironmentAssertionError,
    Session,
    assert_environment,
    classify,
    consent_required,
    detect_cmp,
    egress_probe,
    fingerprint_hash,
    locate_controls,
    symmetry,
    utc_now,
)

CANARY_PORT = 8710
TRACKER_PORT = 8711
CANARY_DIR = Path(__file__).parent / "canary"


# --------------------------------------------------------------------------
# Canary servers
# --------------------------------------------------------------------------

class CanaryHandler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        files = {
            "/canary": "canary.html",
            "/control": "control.html",
            "/probe": "probe.html",
            "/two-step": "two-step.html",
            "/icon-only": "icon-only.html",
        }
        if path in files:
            body = (CANARY_DIR / files[path]).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/sw.js":
            body = b"self.addEventListener('fetch', e => {});"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)


class TrackerHandler(BaseHTTPRequestHandler):
    """Sets a cookie from a third-party subresource response."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = b"window.__tracker_loaded = true;"
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript")
        self.send_header("Set-Cookie", "IDE=third-party-test; Path=/; Max-Age=86400")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


def start_servers() -> list[ThreadingHTTPServer]:
    servers = []
    for port, handler in ((CANARY_PORT, CanaryHandler), (TRACKER_PORT, TrackerHandler)):
        srv = ThreadingHTTPServer(("127.0.0.1", port), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
    return servers


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def settle(ms: int = SETTLE_MS) -> None:
    time.sleep(ms / 1000)


def goto(session: Session, url: str, timeout: int = 45000) -> dict:
    """Navigate with an http/https fallback. Records what actually loaded."""
    attempts = [url]
    if url.startswith("https://"):
        attempts.append("http://" + url[8:])
    elif url.startswith("http://"):
        attempts.append("https://" + url[7:])
    last = None
    for attempt in attempts:
        try:
            resp = session.page.goto(attempt, wait_until="domcontentloaded", timeout=timeout)
            settle()
            return {
                "requested": url,
                "landed": session.page.url,
                "status": resp.status if resp else None,
                "title": (session.page.title() or "")[:200],
                "ok": True,
            }
        except Exception as e:
            last = str(e).split("\n")[0][:300]
    return {"requested": url, "landed": session.page.url, "ok": False, "error": last}


def screenshot(session: Session, site_id: str, phase: str) -> str | None:
    path = session.run_dir / "screens" / f"{site_id}__{phase}.png"
    try:
        session.page.screenshot(path=str(path), full_page=False)
        return str(path)
    except Exception:
        return None


def cookie_summary(cookies: list[dict]) -> dict:
    marked = []
    for c in cookies:
        k = classify(c["name"], c["domain"])
        marked.append({**c, **k})
    return {
        "total": len(marked),
        "consent_required": [c for c in marked if c["route"] == "consent_required"],
        "statistical": [c for c in marked if c["route"] == "statistical"],
        "unclassified": [c for c in marked if c["route"] == "unclassified"],
        "all": marked,
    }


def click_control(session: Session, control: dict) -> dict:
    frame = session.page.frames[control["frame"]]
    try:
        frame.click(control["selector"], timeout=8000)
        return {"clicked": True, "text": control["text"], "frame": control["frame"]}
    except Exception as e:
        try:
            frame.eval_on_selector(
                control["selector"], "el => el.click()"
            )
            return {"clicked": True, "text": control["text"], "via": "js", "frame": control["frame"]}
        except Exception as e2:
            return {"clicked": False, "error": str(e2).split("\n")[0][:200]}


# --------------------------------------------------------------------------
# Per-site protocol
# --------------------------------------------------------------------------

def run_site(site: dict, run_dir: Path, headless: bool) -> dict:
    sid = site["site_id"]
    url = site["url"]
    record: dict = {
        "site_id": sid,
        "url": url,
        "name": site.get("name", ""),
        "tested_utc": utc_now(),
        "phases": {},
    }
    profile_dir = run_dir / "profiles" / sid

    with Session(site_id=sid, url=url, headless=headless, profile_dir=profile_dir, run_dir=run_dir) as s:
        record["fingerprint"] = assert_environment(s)
        record["fingerprint_hash"] = fingerprint_hash(record["fingerprint"])
        record["profile_was_empty"] = s.profile_was_empty

        # ---- Phase 1: pre-choice state -----------------------------------
        nav = goto(s, url)
        record["phases"]["load"] = nav
        if not nav["ok"]:
            record["status"] = "unreadable"
            record["phases"]["pre_choice"] = {
                "cookies": cookie_summary(s.cookies()),
                "storage": s.storage(),
                "requests": len(s.requests),
            }
            record["screenshot"] = screenshot(s, sid, "failed")
            return record

        pre_cookies = s.cookies()
        pre = cookie_summary(pre_cookies)
        controls = locate_controls(s)
        cmp_info = detect_cmp(s)
        record["phases"]["pre_choice"] = {
            "cookies": pre,
            "storage": s.storage(),
            "requests": len(s.requests),
            "cmp": cmp_info,
            "controls": {
                "reject_count": controls["reject_count"],
                "accept_count": controls["accept_count"],
                "reject": controls["reject"],
                "accept": controls["accept"],
            },
            "symmetry": symmetry(controls),
        }
        record["screenshot_pre"] = screenshot(s, sid, "pre")

        # ---- Phase 2: reject, reload -------------------------------------
        if controls["reject"]:
            click = click_control(s, controls["reject"])
            record["phases"]["reject_click"] = click
            settle()
            reload_ok = True
            try:
                s.page.reload(wait_until="domcontentloaded", timeout=45000)
                settle()
            except Exception as e:
                reload_ok = False
                record["phases"]["reject_click"]["reload_error"] = str(e)[:200]

            post_cookies = s.cookies()
            post = cookie_summary(post_cookies)
            record["phases"]["post_reject"] = {
                "cookies": post,
                "storage": s.storage(),
                "reload_ok": reload_ok,
            }
            record["screenshot_post"] = screenshot(s, sid, "post")

            # ---- Phase 3: re-set or never-removed? -----------------------
            lingering = [c for c in post["consent_required"]]
            if lingering:
                names = {(c["name"], c["domain"], c["path"]) for c in lingering}
                deleted = s.delete_cookies(
                    lambda c: (c["name"], c["domain"], c["path"]) in names
                )
                try:
                    s.page.reload(wait_until="domcontentloaded", timeout=45000)
                    settle()
                except Exception:
                    pass
                after = cookie_summary(s.cookies())
                returned = [
                    c for c in after["consent_required"]
                    if (c["name"], c["domain"], c["path"]) in names
                ]
                record["phases"]["reset_test"] = {
                    "deleted": deleted,
                    "returned_after_delete_and_reload": returned,
                    "verdict": "re_set_after_refusal" if returned else "never_removed",
                }
            else:
                record["phases"]["reset_test"] = {"verdict": "clean"}
        else:
            record["phases"]["post_reject"] = {"skipped": "no reject control found"}

        record["status"] = "ok"
        record["requests"] = s.requests[:4000]
        record["console"] = s.console[:500]
    return record


# --------------------------------------------------------------------------
# Isolation proof
# --------------------------------------------------------------------------

def prove_isolation(out: Path, headless: bool) -> dict:
    """
    Three readings. The middle one is the point: the detector must be able to
    FAIL. A leak test that cannot fail proves nothing.
    """
    out.mkdir(parents=True, exist_ok=True)
    start_servers()
    canary = f"http://127.0.0.1:{CANARY_PORT}/canary"
    probe = f"http://127.0.0.1:{CANARY_PORT}/probe"
    result: dict = {"started_utc": utc_now(), "canary": canary, "checks": {}}

    shared = out / "profiles" / "shared-control"

    # 1. Writer: plant state in a profile we deliberately keep.
    with Session("writer", canary, headless, shared, out, keep_profile=True) as s:
        fp = assert_environment(s)
        nav = goto(s, canary, timeout=30000)
        planted = cookie_summary(s.cookies())
        result["checks"]["writer"] = {
            "navigated": nav,
            "planted_consent_required": [c["name"] for c in planted["consent_required"]],
            "third_party_seen": [c["name"] for c in s.cookies() if "localhost" in (c["domain"] or "")],
            "storage": s.storage(),
        }

    # 2. Positive control: reuse the same profile. The detector MUST find the marker.
    #    The probe page reads state and writes none, so anything it sees came
    #    from the previous test.
    with Session("reuse", probe, headless, shared, out, keep_profile=True) as s:
        goto(s, probe, timeout=30000)
        c = s.cookies()
        found = [x["name"] for x in consent_required(c)]
        st = s.storage()
        result["checks"]["positive_control_reused_profile"] = {
            "consent_required_found": found,
            "local_storage_keys": list((st.get("local") or {}).keys()),
            "caches": st.get("caches"),
            "probe_saw": s.page.evaluate("window.__probe || null"),
            "detected_leak": bool(found) or bool((st.get("local") or {})),
        }

    # 3. The real test: a brand new profile. Must find nothing.
    fresh = out / "profiles" / "fresh"
    with Session("fresh", probe, headless, fresh, out) as s:
        fp = assert_environment(s)
        goto(s, probe, timeout=30000)
        c = s.cookies()
        found = [x["name"] for x in consent_required(c)]
        st = s.storage()
        result["checks"]["fresh_profile"] = {
            "consent_required_found": found,
            "local_storage_keys": list((st.get("local") or {}).keys()),
            "caches": st.get("caches"),
            "service_workers": st.get("serviceWorkers"),
            "probe_saw": s.page.evaluate("window.__probe || null"),
        }
    result["checks"]["fresh_profile"]["profile_deleted_after"] = not fresh.exists()

    # 4. Negative control: clean page must yield zero consent-required cookies.
    with Session("control", f"http://127.0.0.1:{CANARY_PORT}/control", headless,
                 out / "profiles" / "control", out) as s:
        goto(s, f"http://127.0.0.1:{CANARY_PORT}/control", timeout=30000)
        c = s.cookies()
        found = [x["name"] for x in consent_required(c)]
        result["checks"]["negative_control_clean_page"] = {
            "all_cookies": [x["name"] for x in c],
            "consent_required_found": found,
        }

    shutil.rmtree(shared, ignore_errors=True)

    # Verdict
    pos = result["checks"]["positive_control_reused_profile"]["detected_leak"]
    neg = result["checks"]["fresh_profile"]
    neg_clean = not neg["consent_required_found"] and not neg["local_storage_keys"]
    clean_page = not result["checks"]["negative_control_clean_page"]["consent_required_found"]
    result["verdict"] = {
        "detector_can_detect_contamination": pos,
        "fresh_profile_is_clean": neg_clean,
        "classifier_has_no_false_positive_on_control": clean_page,
        "passed": bool(pos and neg_clean and clean_page),
    }
    result["finished_utc"] = utc_now()
    (out / "isolation_proof.json").write_text(json.dumps(result, indent=2))
    return result


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def load_sites(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    seen, out = set(), []
    for r in rows:
        url = (r.get("url") or "").strip()
        if not url:
            continue
        key = url.rstrip("/").lower().replace("https://", "").replace("http://", "")
        if key in seen:
            continue
        seen.add(key)
        out.append({"site_id": r.get("site_id") or f"S{len(out)+1:03d}", "url": url, "name": r.get("name", "")})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("prove")
    p.add_argument("--out", default="runs/proof")
    p.add_argument("--headless", action="store_true")

    a = sub.add_parser("audit")
    a.add_argument("--sites", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--limit", type=int)
    a.add_argument("--headless", action="store_true")

    t = sub.add_parser("selftest")
    t.add_argument("--url", required=True)
    t.add_argument("--out", default="runs/selftest")
    t.add_argument("--headless", action="store_true")

    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    if args.cmd == "prove":
        r = prove_isolation(out, args.headless)
        print(json.dumps(r["verdict"], indent=2))
        return 0 if r["verdict"]["passed"] else 1

    if args.cmd == "selftest":
        rec = run_site({"site_id": "selftest", "url": args.url}, out, args.headless)
        print(json.dumps({k: rec[k] for k in ("site_id", "status", "fingerprint_hash") if k in rec}, indent=2))
        print("pre-choice consent-required:", [c["name"] for c in rec["phases"]["pre_choice"]["cookies"]["consent_required"]])
        (out / "selftest.json").write_text(json.dumps(rec, indent=2))
        return 0

    sites = load_sites(args.sites)
    if args.limit:
        sites = sites[: args.limit]

    prov = {
        "started_utc": utc_now(),
        "expected_tz": EXPECTED_TZ,
        "expected_locale": os.environ.get("AUDIT_LOCALE", "en-GB"),
        "headless": args.headless,
        "site_count": len(sites),
        "python": sys.version.split()[0],
    }
    (out / "provenance.json").write_text(json.dumps(prov, indent=2))

    records = []
    with open(out / "records.jsonl", "w", encoding="utf-8") as fh:
        for i, site in enumerate(sites, 1):
            print(f"[{i}/{len(sites)}] {site['site_id']} {site['url']}", flush=True)
            try:
                rec = run_site(site, out, args.headless)
            except EnvironmentAssertionError as e:
                print("ENVIRONMENT ASSERTION FAILED — aborting run:", e, file=sys.stderr)
                return 2
            except Exception as e:
                rec = {"site_id": site["site_id"], "url": site["url"], "status": "error",
                       "error": str(e)[:400], "tested_utc": utc_now()}
            records.append(rec)
            fh.write(json.dumps(rec) + "\n")
            fh.flush()

    summary = summarise(records)
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return 0


def summarise(records: list[dict]) -> dict:
    ok = [r for r in records if r.get("status") == "ok"]
    pre = [r for r in ok if r["phases"]["pre_choice"]["cookies"]["consent_required"]]
    reset = [r for r in ok if r["phases"].get("reset_test", {}).get("verdict") == "re_set_after_refusal"]
    never = [r for r in ok if r["phases"].get("reset_test", {}).get("verdict") == "never_removed"]
    return {
        "tested": len(records),
        "usable": len(ok),
        "unreadable": len([r for r in records if r.get("status") in ("unreadable", "error")]),
        "pre_choice_consent_required": len(pre),
        "pre_choice_sites": [r["site_id"] for r in pre],
        "re_set_after_refusal": [r["site_id"] for r in reset],
        "never_removed": [r["site_id"] for r in never],
        "fingerprint_hashes": sorted({r.get("fingerprint_hash") for r in ok}),
    }


if __name__ == "__main__":
    raise SystemExit(main())
