# Cookie audit: isolation specification and validity protocol

Version 1.0 — 18 November 2026
Companion to `harness.py`, `run.py`, `canary/`

---

## 1. The claim

This document specifies what the harness guarantees, how each guarantee is **proved**, and what it explicitly does not guarantee. The distinction matters: "everything is isolated" is unfalsifiable and therefore not a scientific claim. "Every test starts from a provably empty client state, and here is the test that fails when it doesn't" is falsifiable, and is what the code implements.

Three claims, each with a proof:

| Claim | How it is proved |
|---|---|
| Every test begins with an empty client state | A probe run in a fresh profile must observe zero cookies, zero storage, zero caches, zero service workers |
| The detector is capable of detecting contamination | The same probe run against a *deliberately reused* profile must find the planted marker |
| The classifier does not manufacture violations | A control page setting only a strictly-necessary cookie must yield zero consent-required cookies |

All three must pass before an audit run is treated as data. `run.py prove` exits non-zero otherwise.

---

## 2. The isolation boundary

Each test gets **its own browser process** and **its own profile directory**, which is deleted on exit. Not a new context inside a shared process.

This is the substantive difference. Contexts isolate cookies and DOM storage, but they share the process-level network stack: the DNS cache, the TLS session-ticket cache, the socket pool, and HSTS state. A test that inherits a warm TLS session to `facebook.net` is not independent of the test that warmed it. One process per test closes that.

State surfaces and how each is handled:

| Surface | Mechanism |
|---|---|
| Cookies (first-party) | Fresh profile; verified empty before navigation |
| Cookies (`HttpOnly`) | `Storage.getCookies` is browser-level, not `document.cookie` |
| Cookies (third-party, partitioned) | Captured, including `partitionKey.topLevelSite` |
| `localStorage` / `sessionStorage` | Fresh profile; verified empty |
| IndexedDB / CacheStorage | Fresh profile; verified empty |
| Service workers | Fresh profile; verified count is zero |
| HTTP cache | Fresh profile, deleted after |
| DNS cache | Fresh process |
| TLS session tickets | Fresh process |
| HSTS / transport state | Fresh profile |
| BFCache | Fresh process; single navigation per phase |
| Extensions | None installed |
| Autofill / saved credentials | `--password-store=basic`, `--use-mock-keychain`, never signed in |
| Background networking | `--disable-background-networking`, `--disable-component-update`, `--disable-sync`, `--disable-domain-reliability` |
| Downloads | Disabled |
| Geolocation / permissions | Never granted; not requested |

The full argument list is in `BASE_ARGS` in `harness.py`. Every flag there changes behaviour, so every flag is a methodological decision that belongs in the report appendix.

---

## 3. Environment assertions — refuse, don't spoof

The harness does not fake the timezone or the locale. It **asserts** them and aborts if they are wrong. A test run in the wrong environment is worse than no test, because it produces a number that looks valid.

Checked at the start of every test:

- `Intl.DateTimeFormat().resolvedOptions().timeZone` equals `AUDIT_TZ` (default `Europe/London`)
- `navigator.language` starts with `AUDIT_LOCALE` (default `en-GB`)
- the profile directory was empty at launch
- the cookie jar was empty at launch

Any failure raises `EnvironmentAssertionError` and aborts the whole run, not just the test.

**Two consequences for local running.**

First, the timezone must be the machine's real timezone, not an override. On your own machine in the UK that is `Europe/London` and the assertion passes untouched. The offset is checked too: in November it must be `0` (GMT); between late March and late October it must be `-60` (BST). A harness that pins UTC to be "safe" is wrong for seven months of the year.

Second, **do not run headless for the audit.** Headless Chrome reports `HeadlessChrome` in the user agent, and consent platforms and bot protection treat it differently. My sandbox run demonstrates this: the UA string contains `HeadlessChrome/156`. Use headed mode. On Linux that means `xvfb-run`; on macOS and Windows it is the default.

---

## 4. The vantage point

The audit is about what a UK visitor experiences, so the network path is part of the method, not an implementation detail.

`egress_probe()` records the egress IP at the start and end of a run. It is **recorded, not asserted**, because residential IPs move: ISPs re-lease them, and CGNAT means an address can be shared with other households. The honest guarantee is "we recorded the IP for every run and flagged any change", not "the IP was constant".

Practical rules:

- One machine, one connection, no VPN, for the whole run.
- Record the IP before and after; abort if it changes mid-run.
- Record the ASN and whether it looks residential. A datacentre IP is not a UK visitor.
- Do not mix vantage points across the baseline and the re-run, or the delta measures the network.

The sandbox test in this repository is a **mechanics test, not a finding**. Its egress is a cloud address outside the UK, so its readings cannot be compared with the November baseline.

---

## 5. The protocol, per site

| Phase | Action | Captured |
|---|---|---|
| 0 | Assert environment | timezone, locale, empty profile, empty jar, fingerprint |
| 1 | Navigate, settle 4s | status, landed URL, title, all cookies, all storage, request log with initiators, screenshot |
| 2 | Locate controls | accept and reject candidates across all frames and open shadow roots, with bounding boxes, font sizes, colours, DOM order |
| 3 | Measure symmetry | area ratio, presence on first layer, DOM order, font size parity |
| 4 | Click reject, settle, reload | post-refusal cookie set, whether the banner reappeared |
| 5 | Re-set test | delete only the consent-required cookies, reload once, observe whether they return |

Phase 5 is the analytically important one, because it separates two defects that look identical in a cookie dump:

- **`never_removed`** — the cookie was set before the choice and simply was not cleaned up after refusal. A deletion bug.
- **`re_set_after_refusal`** — the cookie was deleted, and the site set it again while the stored refusal was still in place. The site is overriding an explicit refusal. This is the serious one, and it is the finding that survives a hostile reading.

The distinction is only available because the CMP's own consent cookie is left intact while the marketing cookies are deleted.

---

## 6. What is not guaranteed

Stated plainly, because a report that hides these will be taken apart by anyone competent:

1. **Server-side state.** If an ad server, CDN or CMP has previously seen this IP, this browser fingerprint or this consent signal, it may behave differently. Clearing the client cannot clear the server. This is the irreducible limit of any client-side audit, and it is why one run per site is a snapshot rather than a property.
2. **IP identity.** Recorded, not guaranteed. CGNAT and dynamic leases mean the "same" IP may be shared or reassigned.
3. **Network path.** Your ISP's resolver and any transparent proxy sit outside the harness.
4. **The site may change during the run.** Black Friday banners, A/B tests, and deploys all move the target. Record the page hash and the timestamp; flag sites whose content hash changes between runs.
5. **One fingerprint.** Running locally means one machine's fonts, GPU and screen. That is authentic for a visitor but not reproducible on another machine. Reproducibility of the *finding* is preserved because the site owner repeats it on their own machine.
6. **Human judgement in phase 2.** Control detection is heuristic. It is measured, not assumed: the reject count and the clicked label are recorded for every site, and a sample must be manually verified.

---

## 7. Validity requirements beyond isolation

Isolation is the floor. A scientific test also needs:

- **Pre-registration.** Fix the site list, the protocol, the definitions and the analysis before collecting data. Write it down with a date. Post-hoc definitions are how audits become advocacy.
- **Positive and negative controls.** The canary page and the clean control page. Run both in every batch, not once at the start.
- **Replication.** Three runs per site, on different days where possible. Report per-site consistency: a cookie present in 1 of 3 runs is a different finding from 3 of 3, and the difference is usually an A/B test or a tag that loads intermittently.
- **Order randomisation.** Test order must not follow the site list, because CDN and CMP behaviour drifts during a long run.
- **Blinding in coding.** Whoever classifies the results should not know which site produced them, where the identity is not needed for the classification.
- **Quantified measurement error.** The canary gives sensitivity; the control gives specificity. Report both. "The figures are probably too low" becomes "the instrument detected 100% of planted violations and produced 0 false positives across N control runs".
- **A stated falsifier.** Write down in advance what result would disprove the thesis. For a "long tail is non-compliant" claim: a random sample of 50 sites with zero pre-consent violations would do it.

---

## 8. Running it locally

```bash
pip3 install playwright
python3 -m playwright install chromium     # or point AUDIT_CHROME at your own

# 1. Prove the boundary. Do this every day you collect data.
python3 run.py prove --out runs/proof

# 2. Check one site end to end before committing to the batch.
python3 run.py selftest --url https://example.co.uk --out runs/selftest

# 3. The batch.
python3 run.py audit --sites sites.csv --out runs/2026-11-18
```

Outputs, per run:

```
runs/<date>/
  provenance.json      timezone, locale, headless flag, site count
  isolation_proof.json the three readings and the verdict
  records.jsonl        one record per site, all phases
  summary.json         counts, site lists, fingerprint hashes
  har/<site>.har       full network archive
  screens/<site>__<phase>.png
```

`fingerprint_hashes` in `summary.json` should contain exactly one value. If it contains more than one, the machine changed under the run and the affected records are invalid.

---

## 9. Known gaps to close before the batch

- The vendor dictionary covers the common names and the major domains. `unclassified` is a real category and must be reported as such, not silently dropped — several Shopify, RTB House and Ometria cookies currently land there.
- Control detection does not yet handle cross-origin iframes that refuse script access, or closed shadow roots. Both are recorded as "not found", which is honest but must be reported as a coverage gap.
- No LLM fallback for ambiguous banners yet. A site whose reject control is labelled "Continue without accepting" is caught by the regex; one labelled with an icon only is not.
- `requests` is capped at 4,000 per site. Raise it or sample if a site is heavier.
