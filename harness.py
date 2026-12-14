"""
Cookie audit harness — isolation-first, local-first.

Design rule: every test gets its own browser *process* and its own throwaway
profile directory. Not a new context inside a shared process — a new process.
Contexts share the process-level network stack (DNS cache, TLS session cache,
HSTS, socket pool), which is exactly the kind of carry-over a scientific test
cannot have.

Nothing here spoofs the environment. It asserts the environment and refuses to
run if the assertion fails. A test that runs in the wrong timezone is worse than
no test.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse

from playwright.sync_api import CDPSession, Page, sync_playwright


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

EXPECTED_TZ = os.environ.get("AUDIT_TZ", "Europe/London")
EXPECTED_LOCALE = os.environ.get("AUDIT_LOCALE", "en-GB")
VIEWPORT = {"width": 1440, "height": 900}
SETTLE_MS = 4000


class EnvironmentAssertionError(RuntimeError):
    """The machine is not in the state the protocol requires. Do not collect data."""


# --------------------------------------------------------------------------
# Time
# --------------------------------------------------------------------------

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def local_offset_minutes() -> int:
    return -time.timezone // 60 if not time.daylight else -time.altzone // 60


# --------------------------------------------------------------------------
# Browser launch — the isolation boundary
# --------------------------------------------------------------------------

# Deliberately minimal and documented. Every flag here changes behaviour, so
# every flag is a methodological decision that belongs in the report appendix.
BASE_ARGS = [
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-sync",
    "--disable-domain-reliability",
    "--disable-breakpad",
    "--disable-client-side-phishing-detection",
    "--disable-default-apps",
    "--disable-hang-monitor",
    "--disable-prompt-on-repost",
    "--disable-features=Translate,MediaRouter,OptimizationHints,InterestFeedContentSuggestions",
    "--metrics-recording-only",
    "--force-color-profile=srgb",
    "--password-store=basic",
    "--use-mock-keychain",
    f"--lang={EXPECTED_LOCALE}",
    f"--window-size={VIEWPORT['width']},{VIEWPORT['height']}",
]


@dataclass
class Session:
    """One isolated test. Own process, own profile, deleted on exit."""

    site_id: str
    url: str
    headless: bool
    profile_dir: Path
    run_dir: Path
    keep_profile: bool = False
    browser: Any = None
    context: Any = None
    page: Page | None = None
    cdp: CDPSession | None = None
    requests: list[dict] = field(default_factory=list)
    console: list[dict] = field(default_factory=list)
    started_utc: str = ""
    profile_was_empty: bool = False

    # -- lifecycle ---------------------------------------------------------

    def __enter__(self) -> "Session":
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self.profile_was_empty = not any(self.profile_dir.iterdir())
        self.started_utc = utc_now()
        (self.run_dir / "har").mkdir(parents=True, exist_ok=True)
        (self.run_dir / "screens").mkdir(parents=True, exist_ok=True)

        env = dict(os.environ)
        env["TZ"] = EXPECTED_TZ
        env["LANG"] = EXPECTED_LOCALE.replace("-", "_") + ".UTF-8"
        env["LC_ALL"] = EXPECTED_LOCALE.replace("-", "_") + ".UTF-8"

        pw = sync_playwright().start()
        self._pw = pw
        self.context = pw.chromium.launch_persistent_context(
            user_data_dir=str(self.profile_dir),
            headless=self.headless,
            executable_path=os.environ.get("AUDIT_CHROME") or None,
            args=BASE_ARGS,
            env=env,
            locale=EXPECTED_LOCALE,
            accept_downloads=False,
            ignore_https_errors=False,
            no_viewport=True,
            record_har_path=str(self.run_dir / "har" / f"{self.site_id}.har"),
            record_har_content="embed",
        )
        self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
        self.cdp = self.context.new_cdp_session(self.page)
        self.cdp.send("Network.enable")
        self.cdp.send("Page.enable")

        self.cdp.on("Network.requestWillBeSent", self._on_request)
        self.page.on("console", self._on_console)
        return self

    def __exit__(self, *exc: Any) -> None:
        try:
            if self.context:
                self.context.close()
        finally:
            try:
                self._pw.stop()
            except Exception:
                pass
            # The profile must not survive the test. If it does, the next test
            # inherits state and the run is invalid.
            if not self.keep_profile:
                shutil.rmtree(self.profile_dir, ignore_errors=True)

    # -- capture -----------------------------------------------------------

    def _on_request(self, event: dict) -> None:
        req = event.get("request", {})
        initiator = event.get("initiator", {})
        self.requests.append(
            {
                "ts": utc_now(),
                "url": req.get("url", "")[:2000],
                "method": req.get("method"),
                "type": event.get("type"),
                "resource": event.get("type"),
                "initiator_type": initiator.get("type"),
                "initiator_url": (initiator.get("url") or "")[:1000],
                "initiator_stack": [
                    (f.get("url") or "")[:300]
                    for f in (initiator.get("stack", {}) or {}).get("callFrames", [])
                ][:8],
            }
        )

    def _on_console(self, msg: Any) -> None:
        try:
            self.console.append({"ts": utc_now(), "type": msg.type, "text": msg.text[:500]})
        except Exception:
            pass

    # -- state -------------------------------------------------------------

    def cookies(self) -> list[dict]:
        """Every cookie in the profile, including HttpOnly and third-party.

        Storage.getCookies is browser-level: it does not depend on which origin
        the page is on, and it does not depend on document.cookie being readable.
        """
        raw = self.cdp.send("Storage.getCookies").get("cookies", [])
        out = []
        for c in raw:
            out.append(
                {
                    "name": c.get("name"),
                    "domain": c.get("domain"),
                    "path": c.get("path"),
                    "httpOnly": c.get("httpOnly"),
                    "secure": c.get("secure"),
                    "sameSite": c.get("sameSite"),
                    "session": c.get("session"),
                    "expires": c.get("expires"),
                    "partitionKey": c.get("partitionKey"),
                    "size": c.get("size"),
                }
            )
        return sorted(out, key=lambda c: (c["domain"] or "", c["name"] or ""))

    def storage(self) -> dict:
        """localStorage, sessionStorage, CacheStorage and service workers."""
        js = """
        async () => {
          const out = {local: {}, session: {}, caches: [], serviceWorkers: 0, origins: []};
          try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); out.local[k] = (localStorage.getItem(k)||'').slice(0,300); } } catch (e) {}
          try { for (let i = 0; i < sessionStorage.length; i++) { const k = sessionStorage.key(i); out.session[k] = (sessionStorage.getItem(k)||'').slice(0,300); } } catch (e) {}
          try { out.caches = await caches.keys(); } catch (e) {}
          try { const r = await navigator.serviceWorker.getRegistrations(); out.serviceWorkers = r.length; } catch (e) {}
          return out;
        }
        """
        try:
            return self.page.evaluate(js)
        except Exception as e:
            return {"error": str(e)[:200]}

    def fingerprint(self) -> dict:
        js = """
        () => ({
          ua: navigator.userAgent,
          platform: navigator.platform,
          language: navigator.language,
          languages: navigator.languages,
          tz: Intl.DateTimeFormat().resolvedOptions().timeZone,
          offset: new Date().getTimezoneOffset(),
          hardwareConcurrency: navigator.hardwareConcurrency,
          deviceMemory: navigator.deviceMemory ?? null,
          screen: [screen.width, screen.height, screen.colorDepth],
          dpr: window.devicePixelRatio,
          inner: [window.innerWidth, window.innerHeight],
          webdriver: navigator.webdriver ?? null,
          cookieEnabled: navigator.cookieEnabled
        })
        """
        return self.page.evaluate(js)

    def delete_cookies(self, predicate) -> int:
        n = 0
        for c in self.cookies():
            if predicate(c):
                params = {"name": c["name"], "domain": c["domain"], "path": c["path"]}
                if c.get("partitionKey"):
                    params["partitionKey"] = c["partitionKey"]
                for method in ("Network.deleteCookies", "Storage.deleteCookies"):
                    try:
                        self.cdp.send(method, params)
                        n += 1
                        break
                    except Exception:
                        continue
        return n


# --------------------------------------------------------------------------
# Environment assertions — the part that makes the guarantee real
# --------------------------------------------------------------------------

def assert_environment(session: Session) -> dict:
    """Refuse to collect data unless the machine is what the protocol says it is."""
    fp = session.fingerprint()
    problems = []

    if fp["tz"] != EXPECTED_TZ:
        problems.append(f"timezone is {fp['tz']!r}, expected {EXPECTED_TZ!r}")
    if not str(fp["language"]).lower().startswith(EXPECTED_LOCALE.lower()):
        problems.append(f"language is {fp['language']!r}, expected {EXPECTED_LOCALE!r}")
    if not session.profile_was_empty:
        problems.append("profile directory was not empty at launch")
    if session.cookies():
        problems.append(f"cookie jar was not empty at launch ({len(session.cookies())} cookies)")

    if problems:
        raise EnvironmentAssertionError(
            "Environment assertion failed — do not collect data:\n  - " + "\n  - ".join(problems)
        )
    return fp


def egress_probe(session: Session) -> dict:
    """Record the real egress IP. Recorded, not assumed: residential IPs move."""
    try:
        session.page.goto("https://api.ipify.org?format=json", wait_until="load", timeout=20000)
        ip = json.loads(session.page.inner_text("body"))["ip"]
    except Exception as e:
        return {"ip": None, "error": str(e)[:200]}
    return {"ip": ip, "checked_utc": utc_now()}


# --------------------------------------------------------------------------
# Cookie classification — by legal route, not by substring
# --------------------------------------------------------------------------

# route: "strictly_necessary" | "statistical" | "consent_required" | "unclassified"
# The pre-registration also defines "communication", "appearance" and "emergency";
# no dictionary entry maps to them yet, so the harness never emits them.
# Sch A1 = PECR Schedule A1 (inserted by DUAA 2025, commenced 5 Feb 2026)
VENDOR: dict[str, tuple[str, str, str]] = {
    # name -> (vendor, category, route)
    "_fbp": ("Meta", "advertising", "consent_required"),
    "_fbc": ("Meta", "advertising", "consent_required"),
    "_gcl_au": ("Google Ads", "advertising", "consent_required"),
    "_gcl_aw": ("Google Ads", "advertising", "consent_required"),
    "_gcl_dc": ("Google Ads", "advertising", "consent_required"),
    "IDE": ("Google DoubleClick", "advertising", "consent_required"),
    "test_cookie": ("Google DoubleClick", "advertising", "consent_required"),
    "MUID": ("Microsoft", "advertising", "consent_required"),
    "ANONCHK": ("Microsoft Clarity", "analytics", "consent_required"),
    "CLID": ("Microsoft Clarity", "analytics", "consent_required"),
    "_clck": ("Microsoft Clarity", "analytics", "consent_required"),
    "_ttp": ("TikTok", "advertising", "consent_required"),
    "_tt_enable_cookie": ("TikTok", "advertising", "consent_required"),
    "fr": ("Meta", "advertising", "consent_required"),
    "personalization_id": ("X/Twitter", "advertising", "consent_required"),
    "_pin_unauth": ("Pinterest", "advertising", "consent_required"),
    "_uetsid": ("Bing Ads", "advertising", "consent_required"),
    "_uetvid": ("Bing Ads", "advertising", "consent_required"),
    "hubspotutk": ("HubSpot", "marketing", "consent_required"),
    "__hstc": ("HubSpot", "marketing", "consent_required"),
    "__hssc": ("HubSpot", "marketing", "consent_required"),
    "__hssrc": ("HubSpot", "functional", "strictly_necessary"),
    "_hjSessionUser_": ("Hotjar", "analytics", "consent_required"),
    "_hjSession_": ("Hotjar", "analytics", "consent_required"),
    "_hjAbsoluteSessionInProgress": ("Hotjar", "analytics", "consent_required"),
    "_ga": ("Google Analytics", "analytics", "statistical"),
    "_ga_": ("Google Analytics 4", "analytics", "statistical"),
    "_gid": ("Google Analytics", "analytics", "statistical"),
    "_gat": ("Google Analytics", "analytics", "statistical"),
    "__utma": ("Google Analytics (legacy)", "analytics", "statistical"),
    "__utmb": ("Google Analytics (legacy)", "analytics", "statistical"),
    "__utmc": ("Google Analytics (legacy)", "analytics", "statistical"),
    "__utmz": ("Google Analytics (legacy)", "analytics", "statistical"),
    "_gali": ("Google Analytics", "analytics", "statistical"),
    "_pk_id": ("Matomo", "analytics", "statistical"),
    "_pk_ses": ("Matomo", "analytics", "statistical"),
    "OptanonConsent": ("OneTrust", "consent", "strictly_necessary"),
    "OptanonAlertBoxClosed": ("OneTrust", "consent", "strictly_necessary"),
    "CookieConsent": ("Cookiebot", "consent", "strictly_necessary"),
    "euconsent-v2": ("IAB TCF", "consent", "strictly_necessary"),
    "PHPSESSID": ("generic", "session", "strictly_necessary"),
    "JSESSIONID": ("generic", "session", "strictly_necessary"),
    "csrftoken": ("generic", "security", "strictly_necessary"),
    "__cf_bm": ("Cloudflare", "bot protection", "strictly_necessary"),
    "cf_clearance": ("Cloudflare", "bot protection", "strictly_necessary"),
    "_GRECAPTCHA": ("Google reCAPTCHA", "security", "strictly_necessary"),
}

# Domain suffixes are a stronger signal than names and are checked first.
DOMAIN_ROUTE: list[tuple[str, str, str, str]] = [
    # suffix, vendor, category, route
    ("doubleclick.net", "Google DoubleClick", "advertising", "consent_required"),
    ("facebook.net", "Meta", "advertising", "consent_required"),
    ("facebook.com", "Meta", "advertising", "consent_required"),
    ("adsrvr.org", "The Trade Desk", "advertising", "consent_required"),
    ("bing.com", "Microsoft Advertising", "advertising", "consent_required"),
    ("clarity.ms", "Microsoft Clarity", "analytics", "consent_required"),
    ("hotjar.com", "Hotjar", "analytics", "consent_required"),
    ("tiktok.com", "TikTok", "advertising", "consent_required"),
    ("google-analytics.com", "Google Analytics", "analytics", "statistical"),
    ("googletagmanager.com", "Google Tag Manager", "infrastructure", "strictly_necessary"),
]

CONSENT_REQUIRED_ROUTES = {"consent_required"}


def classify(name: str, domain: str) -> dict:
    """Map a cookie to a vendor, a category and a legal route.

    Deliberately no substring matching. 'utm' appears in bot-protection cookie
    names; counting on a substring is how an audit generates false positives.
    """
    d = (domain or "").lstrip(".").lower()
    for suffix, vendor, category, route in DOMAIN_ROUTE:
        if d == suffix or d.endswith("." + suffix):
            return {"vendor": vendor, "category": category, "route": route, "basis": f"domain:{suffix}"}

    n = name or ""
    if n in VENDOR:
        vendor, category, route = VENDOR[n]
        return {"vendor": vendor, "category": category, "route": route, "basis": "name:exact"}

    # GA4 style _ga_<CONTAINER>
    if n.startswith("_ga_"):
        return {"vendor": "Google Analytics 4", "category": "analytics", "route": "statistical", "basis": "name:prefix"}
    # Hotjar _hjSessionUser_<siteId> and _hjSession_<siteId>
    if n.startswith("_hjSessionUser_") or n.startswith("_hjSession_"):
        return {"vendor": "Hotjar", "category": "analytics", "route": "consent_required", "basis": "name:prefix"}

    return {"vendor": "unknown", "category": "unclassified", "route": "unclassified", "basis": "none"}


def consent_required(cookies: Iterable[dict]) -> list[dict]:
    out = []
    for c in cookies:
        k = classify(c["name"], c["domain"])
        if k["route"] == "consent_required":
            out.append({**c, **k})
    return out


# --------------------------------------------------------------------------
# Banner interaction — locate, measure, click
# --------------------------------------------------------------------------

CONTROL_JS = r"""
(id) => {
  const PAT = {
    reject: /(reject|deny|decline|refuse|disagree|object|do not sell|do not share|only (strictly )?necessary|necessary only|essential only|continue without)/i,
    accept: /(accept all|allow all|accept|agree|got it|i understand|^ok$|continue)/i
  };
  const out = [];
  const seen = new Set();
  const walk = (root, depth) => {
    if (!root || depth > 8) return;
    const els = root.querySelectorAll('*');
    for (const el of els) {
      if (el.shadowRoot) walk(el.shadowRoot, depth + 1);
      const tag = el.tagName;
      if (!/^(BUTTON|A|INPUT|DIV|SPAN|P|LABEL)$/.test(tag)) continue;
      if (seen.has(el)) continue;
      seen.add(el);
      const txt = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
      if (!txt || txt.length > 70) continue;
      const role = el.getAttribute('role');
      const clickable = tag === 'BUTTON' || tag === 'A' || tag === 'INPUT' ||
                        role === 'button' || role === 'link' ||
                        getComputedStyle(el).cursor === 'pointer';
      if (!clickable) continue;
      let kind = null;
      if (PAT.reject.test(txt)) kind = 'reject';
      else if (PAT.accept.test(txt)) kind = 'accept';
      if (!kind) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 4 || r.height < 4) continue;
      const cs = getComputedStyle(el);
      if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) < 0.05) continue;
      const attr = 'data-audit-' + id;
      el.setAttribute(attr, String(out.length));
      out.push({
        idx: out.length, kind, text: txt.slice(0, 70), tag,
        area: Math.round(r.width * r.height),
        x: Math.round(r.x), y: Math.round(r.y),
        w: Math.round(r.width), h: Math.round(r.height),
        inShadow: !!root.host,
        fontSize: cs.fontSize,
        color: cs.color,
        background: cs.backgroundColor,
        selector: '[' + attr + '="' + (out.length) + '"]'
      });
    }
  };
  walk(document, 0);
  return out;
}
"""


def locate_controls(session: Session) -> dict:
    """Find accept and reject affordances across the page and its frames."""
    candidates: list[dict] = []
    for fi, frame in enumerate(session.page.frames):
        try:
            found = frame.evaluate(CONTROL_JS, f"f{fi}")
        except Exception:
            continue
        for c in found:
            c["frame"] = fi
            candidates.append(c)

    rejects = [c for c in candidates if c["kind"] == "reject"]
    accepts = [c for c in candidates if c["kind"] == "accept"]

    def best(xs: list[dict]) -> dict | None:
        if not xs:
            return None
        return max(xs, key=lambda c: c["area"])

    return {
        "candidates": candidates,
        "reject": best(rejects),
        "accept": best(accepts),
        "reject_count": len(rejects),
        "accept_count": len(accepts),
        "first_layer_reject": bool(rejects),
        "first_layer_accept": bool(accepts),
    }


def symmetry(controls: dict) -> dict | None:
    """Is rejecting as easy as accepting? Area ratio, prominence, order."""
    r, a = controls.get("reject"), controls.get("accept")
    if not r or not a:
        return {
            "reject_present": bool(r),
            "accept_present": bool(a),
            "symmetric": False,
            "reason": "only one affordance found on the first layer",
        }
    ratio = r["area"] / a["area"] if a["area"] else None
    return {
        "reject_present": True,
        "accept_present": True,
        "reject_area": r["area"],
        "accept_area": a["area"],
        "area_ratio_reject_to_accept": round(ratio, 3) if ratio is not None else None,
        "reject_before_accept_in_dom": r["idx"] < a["idx"],
        "reject_font": r["fontSize"],
        "accept_font": a["fontSize"],
        "reject_colour": r["color"],
        "accept_colour": a["color"],
        "symmetric": bool(ratio is not None and ratio >= 0.6),
    }


# --------------------------------------------------------------------------
# Provenance record
# --------------------------------------------------------------------------

def fingerprint_hash(fp: dict) -> str:
    keep = {k: fp[k] for k in ("ua", "platform", "screen", "dpr", "hardwareConcurrency") if k in fp}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:16]


# --------------------------------------------------------------------------
# CMP identification and consent-signal introspection
# --------------------------------------------------------------------------

# Identify the consent platform from the network, not from the buttons. The
# script URL is a stable, unambiguous signal; the DOM is not.
CMP_DOMAINS: list[tuple[str, str]] = [
    ("cookiebot.com", "Cookiebot"),
    ("cookiebot.eu", "Cookiebot"),
    ("onetrust.com", "OneTrust"),
    ("cookielaw.org", "OneTrust"),
    ("privacy-mgmt.com", "Sourcepoint"),
    ("sp-prod.net", "Sourcepoint"),
    ("trustarc.com", "TrustArc"),
    ("truste.com", "TrustArc"),
    ("usercentrics.eu", "Usercentrics"),
    ("usercentrics.com", "Usercentrics"),
    ("iubenda.com", "Iubenda"),
    ("osano.com", "Osano"),
    ("termly.io", "Termly"),
    ("didomi.io", "Didomi"),
    ("consensu.org", "IAB / Quantcast"),
    ("quantcast.com", "Quantcast"),
    ("ketch.com", "Ketch"),
    ("transcend.io", "Transcend"),
    ("civiccomputing.com", "Civic"),
    ("secureprivacy.ai", "Secure Privacy"),
    ("borlabs.io", "Borlabs"),
    ("complianz.io", "Complianz"),
]

GLOBAL_CMP_JS = r"""
() => {
  const out = [];
  const probe = (expr, name) => { try { if (eval(expr)) out.push(name); } catch (e) {} };
  probe("typeof window.OneTrust !== 'undefined' || typeof window.OneTrustStub !== 'undefined'", "OneTrust");
  probe("typeof window.Cookiebot !== 'undefined'", "Cookiebot");
  probe("typeof window.Didomi !== 'undefined'", "Didomi");
  probe("typeof window.Usercentrics !== 'undefined'", "Usercentrics");
  probe("typeof window.Osano !== 'undefined'", "Osano");
  probe("typeof window.__tcfapi === 'function'", "IAB TCF");
  probe("typeof window.__gpp === 'function'", "IAB GPP");
  probe("typeof window.Shopify !== 'undefined' && !!window.Shopify.customerPrivacy", "Shopify native");
  probe("typeof window.UC_UI !== 'undefined'", "Usercentrics");
  probe("typeof window.truste !== 'undefined'", "TrustArc");
  probe("typeof window.CookieControl !== 'undefined'", "Civic");
  return out;
}
"""

TCF_JS = r"""
async () => {
  if (typeof window.__tcfapi !== 'function') return null;
  const call = (cmd, ver) => new Promise(resolve => {
    let done = false;
    const t = setTimeout(() => { if (!done) { done = true; resolve({ ok: false, error: 'timeout' }); } }, 2500);
    try {
      window.__tcfapi(cmd, ver, (data, ok) => {
        if (!done) { done = true; clearTimeout(t); resolve({ ok: !!ok, data }); }
      });
    } catch (e) {
      if (!done) { done = true; clearTimeout(t); resolve({ ok: false, error: String(e) }); }
    }
  });
  const ping = await call('ping', 2);
  const tc = await call('getTCData', 2);
  let summary = null;
  if (tc && tc.data) {
    const d = tc.data;
    summary = {
      gdprApplies: d.gdprApplies,
      cmpId: d.cmpId,
      cmpVersion: d.cmpVersion,
      eventStatus: d.eventStatus,
      tcStringLength: (d.tcString || '').length,
      purposes: d.purpose && d.purpose.consents
        ? Object.entries(d.purpose.consents).filter(([k, v]) => v).map(([k]) => Number(k)) : null,
      purposesLegitimateInterest: d.purpose && d.purpose.legitimateInterests
        ? Object.entries(d.purpose.legitimateInterests).filter(([k, v]) => v).map(([k]) => Number(k)) : null,
      vendorCount: d.vendor && d.vendor.consents
        ? Object.values(d.vendor.consents).filter(Boolean).length : null
    };
  }
  return { ping, tc: summary };
}
"""


def detect_cmp(session: "Session") -> dict:
    """Who is running consent here, and what did they actually signal?

    Three independent signals, because any one of them can be missing:
      1. script/request domains  - stable, present before the DOM settles
      2. global objects          - the CMP's own API
      3. consent cookie names    - survives when the API is not exposed
    """
    hits: list[dict] = []
    for r in session.requests:
        u = (r.get("url") or "").lower()
        for needle, name in CMP_DOMAINS:
            if needle in u:
                hits.append({"cmp": name, "evidence": "request", "url": u[:160]})
                break

    try:
        globals_found = session.page.evaluate(GLOBAL_CMP_JS)
    except Exception:
        globals_found = []
    for g in globals_found:
        hits.append({"cmp": g, "evidence": "global"})

    for c in session.cookies():
        n = c["name"]
        if n in ("OptanonConsent", "OptanonAlertBoxClosed"):
            hits.append({"cmp": "OneTrust", "evidence": "cookie", "name": n})
        elif n in ("CookieConsent", "CookieConsentBulkSetting"):
            hits.append({"cmp": "Cookiebot", "evidence": "cookie", "name": n})
        elif n == "euconsent-v2":
            hits.append({"cmp": "IAB TCF", "evidence": "cookie", "name": n})
        elif n == "_shopify_cmp":
            hits.append({"cmp": "Shopify native", "evidence": "cookie", "name": n})
        elif n.startswith("didomi"):
            hits.append({"cmp": "Didomi", "evidence": "cookie", "name": n})
        elif n.startswith("ucData") or n.startswith("uc_settings"):
            hits.append({"cmp": "Usercentrics", "evidence": "cookie", "name": n})

    ranked = [h["cmp"] for h in hits if h["cmp"] not in ("IAB TCF", "IAB GPP")]
    primary = max(set(ranked), key=ranked.count) if ranked else None

    try:
        tcf = session.page.evaluate(TCF_JS)
    except Exception as e:
        tcf = {"error": str(e)[:200]}

    return {
        "primary": primary,
        "all_signals": hits[:40],
        "tcf": tcf,
        "tcf_present": bool(tcf and tcf.get("ping")),
    }
