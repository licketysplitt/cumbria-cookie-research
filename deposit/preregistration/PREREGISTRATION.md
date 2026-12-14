# Pre-registration: measurement of pre-consent cookie behaviour on Cumbrian websites

**Status:** draft for deposit — must be deposited and DOI-stamped **before** any data is collected under this protocol
**Version:** 1.0
**Drafted:** 18 November 2026. **Date fixed:** the publication date of this record's DOI.
**Author:** Oliver Warnes, ORCID [0009-0008-1692-2436](https://orcid.org/0009-0008-1692-2436)
**Licence:** CC BY 4.0

This document fixes the protocol, definitions, sampling rules and analysis plan for a
measurement study of cookie behaviour on websites of organisations based in, or operating in, Cumbria, UK.
It is deposited before any data is collected under this protocol, so that the date of the
design is independently verifiable. It is **not** deposited before the author had seen any
data on these sites: exploratory data was collected earlier, as disclosed in §0.

Any departure from this plan is recorded in §10 with a date and a reason. The pre-registration
is not amended; amendments are appended.

---

## 0. Prior data: what the author had already seen

This protocol was written after two exploratory runs on largely the same list of sites. Neither
run used this protocol, and neither is reported here as a finding.

| Run | Date | Sites | Method | Status |
|---|---|---|---|---|
| Exploratory run | 5 November 2026, approx. 01:20–03:15 UTC | 207 listed, 205 loaded | Chrome 156 in the author's own signed-in browser profile, driven by a browser extension; shared cookie jar; first-party cookies and storage cleared per site; names matched against a fixed list plus substrings (`gcl`, `fbp`, `ads`, `utm`, `track`) | Analysed post hoc. Site-level and headline counts were computed. |
| Real-browser cross-check | 3–4 November 2026 | 185 | Desktop Chrome, not a fresh profile; `document.cookie` only; no interaction with consent banners | Compiled as a cross-check of a separate headless run. |

The author therefore knew the approximate prevalence figures from those runs when fixing the
definitions and analysis plan below. The known weaknesses of those runs (shared profile, no
HttpOnly or third-party cookie visibility, substring matching, a single run per site, no measured
error rate) are the reasons for the design choices in §2, §4, §5 and §7. Results collected under
this protocol will not be pooled with the exploratory runs. Any comparison with them will be
labelled exploratory. `CAVEATS.md`, deposited with this record, lists the defects in full.

---

## 1. Research question

What proportion of a defined set of Cumbrian websites stores information on, or accesses
information from, a visitor's device for advertising or other consent-requiring purposes
**before** that visitor has made any choice — and what happens when the visitor refuses?

Three hypotheses, stated as measurements rather than as expectations:

- **H1 (pre-consent storage).** A consent-requiring cookie is present after first page load, with a clean profile and no prior state.
- **H2 (asymmetric refusal).** Where a refusal control exists, it is materially less prominent, or harder to reach, than the acceptance control.
- **H3 (refusal override).** Where a refusal is recorded, a consent-requiring cookie is either never removed, or is re-set on a subsequent page view.

No directional prediction is made about the size of any proportion. The study is descriptive; it does not test a causal mechanism.

---

## 2. Definitions

**Consent-requiring cookie.** A cookie whose purpose falls outside the exceptions in Schedule A1 to PECR (inserted by the Data (Use and Access) Act 2025, commenced 5 February 2026). Operationally, each cookie is classified into exactly one of the routes below, using the dictionary in the harness (§4: `VENDOR` and `DOMAIN_ROUTE` in `harness.py`). That dictionary will be published as `codebook.md` with the dataset.

| Route | Meaning | Source |
|---|---|---|
| `strictly_necessary` | Required to provide a service the user requested; security, fraud, authentication | Sch A1, restated exception |
| `communication` | Solely to transmit a communication over an electronic communications network | Sch A1, retained exception |
| `statistical` | Sole purpose collecting statistics to improve the service; not shared for a third party's own purposes; information and a free means of objection provided | Sch A1 para 5 |
| `appearance` | Sole purpose adapting appearance or functionality to the user's preferences | Sch A1 para 6 |
| `emergency` | Solely to locate a user in response to a request for emergency assistance | Sch A1 |
| `consent_required` | Advertising, targeting, profiling, cross-site recognition, or any purpose outside the above | PECR reg 6 |
| `unclassified` | Vendor or purpose not determinable from the client | — |

`unclassified` is a reported category, not a silent exclusion. Cookies are never classified by name substring.

The classification rule is applied in this order, and the first match wins:

1. **Cookie domain suffix**, e.g. `doubleclick.net` → `consent_required`, `google-analytics.com` → `statistical`. A domain rule overrides any name rule.
2. **Exact cookie name**, e.g. `_fbp`, `_gcl_au`, `__hstc`.
3. **Documented name prefix**, used only where a vendor appends a site or container ID: `_ga_` (Google Analytics 4), `_hjSession_` and `_hjSessionUser_` (Hotjar).
4. Otherwise `unclassified`.

Every record states which basis matched (`domain:<suffix>`, `name:exact`, `name:prefix` or `none`).

Three classification judgements are declared here because they affect the primary figure:

- **Analytics treated as `statistical`.** Google Analytics and Matomo cookies are mapped to `statistical`. The para 5 conditions (statistics as the sole purpose, no sharing for a third party's own purposes, and information with a free means of objecting) cannot be verified from the client. This mapping can therefore understate `consent_required`. §7 sets out the sensitivity analysis for it.
- **Tag manager treated as `strictly_necessary`.** Cookies on `googletagmanager.com` are mapped to `strictly_necessary`, as infrastructure. A tag manager sets few cookies of its own, and the tags it loads are classified by their own domain and name. The mapping is declared so that a reader can reverse it.
- **Routes not yet populated.** No dictionary entry currently maps to `communication`, `appearance` or `emergency`. A cookie that belongs to one of those routes but is not in the dictionary is reported as `unclassified`. Any entries added before data collection are recorded in §10.

**Scope of the measured technologies.** The ICO's April 2026 guidance on storage and access technologies confirms that PECR applies to any technology that stores information on, or gains access to information stored in, a user's device: cookies, pixels, local and session storage, scripts and tags, link decoration, and device fingerprinting. This study measures:

| Technology | Measured | Method |
|---|---|---|
| Cookies, first and third party, including HttpOnly and partitioned | yes | browser-level cookie enumeration |
| `localStorage`, `sessionStorage`, CacheStorage, service workers | yes | in-page enumeration per origin |
| Tracking pixels and tags | yes | request log with initiator attribution |
| Link decoration and navigational tracking | **no** | out of scope |
| Device fingerprinting | **no** | out of scope |

The two exclusions are declared because a study that measures cookies and calls itself a cookie study is narrower than the regulator's scope, and the report must not imply otherwise.

**Pre-choice.** The state of the browser after the page has loaded and settled, and before any interaction with a consent interface.

**Refusal.** Activation of the control whose label or documented API function communicates rejection of non-essential storage, whether by "reject all", "deny", "decline", "only necessary", or the platform's programmatic equivalent.

**Re-set after refusal.** A consent-requiring cookie that, having been deleted after a recorded refusal, reappears on a subsequent page view while the recorded refusal persists.

**Never removed.** A consent-requiring cookie present before the choice and still present after it, which does not reappear once deleted.

---

## 3. Sampling

**Frame.** A convenience sample of 207 URLs, the same list used in the 5 November 2026 exploratory run (§0) and fixed as of that date. Site IDs run from S001 to S212. S034, S037, S114, S137 and S173 are unused, and that gap was already present in the 5 November list. 205 URLs are HTTPS and 2 are HTTP.

**The frame is anonymised, but committed.** Organisations are not named in this record or in any output of the study (§9), so the list of URLs is not published. Instead it is fixed by two cryptographic commitments, so that it cannot be changed after deposit without detection:

- the SHA-256 of the private frame file (`frame.csv`, UTF-8, header `site_id,url`, one row per site in ID order, LF line endings) is `2e5201b8c2c821194a492336269ed34171c27dde658c93de6188bd049d85c416`;
- `frame-commitment.csv`, deposited with this record, gives each site ID with an HMAC-SHA256 of its URL under a 256-bit secret key held by the author.

A keyed hash is used because a plain hash of a URL can be reversed by guessing likely websites. Given the key, a reviewer, editor or regulator can confirm that a particular site was in the frame, or check the whole list, without the list being made public. The key and the frame file are kept by the author and are never deposited.

**How the list was assembled.** The author compiled the list before 5 November 2026, using Google searches and ChatGPT. The aim was to find prominent institutions and businesses based in Cumbria or operating there: public bodies, NHS trusts, major employers, visitor attractions, charities and local firms. The search queries and ChatGPT prompts were not recorded, so the list cannot be regenerated from its sources. The committed `frame.csv` is therefore the frame of record. Because sites were chosen for prominence, any figure describes prominent organisations with a presence in Cumbria, not Cumbrian websites in general. A list built partly from prior suspicion of poor consent practice would measure that suspicion rather than prevalence. No site was chosen because of its cookie or consent practice: prominence, as described above, was the only selection criterion.

**Known departures from the inclusion and deduplication rules below**, which will be resolved by the rules before testing and recorded in the merge log:

- Two registrable domains each appear twice, as two regional pages of one national charity and as the homepage plus a property page of another (S089 with S183, S150 with S181). Under the deduplication rule each pair is merged into one record, giving 205 distinct registrable domains.
- Nine URLs point to a specific page rather than a homepage, for example a regional page on a national organisation's site. The listed URL is the one that will be tested.
- Many listed organisations are national or international bodies with operations in Cumbria, rather than organisations registered there. They are eligible under the inclusion rule below. Where one of them has a Cumbria-specific page, that page is the URL tested; otherwise the national homepage is tested, so its result reflects that organisation's site as a whole, not anything specific to Cumbria.

**Named reference site.** One site outside the frame is tested with every run: `https://webindustry.co.uk`, operated by Web Industry Ltd. **The author owns this company and its website.** It is not part of the 207-site frame, is never counted in any figure or denominator, and is reported separately under the ID `REF01`. Before each run, the author records which cookies, storage and third-party tags the site is configured to set before and after consent. The harness readings for the site are then compared with that record, which gives a real-world check on the instrument alongside the synthetic canary pages (§7). It is the only site named in the study, and it is named with its owner's consent.

**Inclusion.** A site is eligible if it is operated by an organisation that is based in Cumbria or operates premises or services there, serves a public-facing website over HTTP or HTTPS, and resolves and renders in a current desktop browser.

**Deduplication.** One record per registrable domain. Subdomains, regional variants and duplicate entries in the source list are merged before testing; the merge log is published using site IDs only.

**Exclusions.** Sites that fail to load after three attempts across two protocols (HTTPS then HTTP), or that present a bot challenge rather than content, are recorded as `unreadable` or `blocked` and excluded from denominators. The exclusion count is reported.

**No population inference** is made unless the frame is a probability sample. With a convenience sample the report states counts and denominators only. This frame is a convenience sample, so no figure will be presented as the prevalence among "Cumbrian websites". The probability-sample falsifier in §8 cannot be tested on this frame. A probability sample, if drawn later, will be pre-registered as an amendment.

---

## 4. Instrument

Browser measurement harness, version 0.1.0, to be deposited as a companion software record. The code is not under version control, so the version is fixed by the SHA-256 of each file:

| File | SHA-256 |
|---|---|
| `harness.py` | `f5a5db66e62c35acfcc36d01fb9d1c4c1406b6da5a73472a9ae037c011fc8112` |
| `run.py` | `9ec9d879423faddc5c6e39befe972b71daa489b097617fb3e30320bbd1e79358` |
| `canary/canary.html` | `d84e3f3c01331cbb6c83f637db20d8ada0aafe7e5548e0795b4d2c5d8b53f2ac` |
| `canary/control.html` | `02d79f442906f374628f6a45bdf87ccfa4a71c02e248f7322fe97f31544da83f` |
| `canary/icon-only.html` | `800c2841888418653920b6c66be4889c19d6c99c31bd2733d49289c6fd348e6f` |
| `canary/probe.html` | `130760dd57e3c3f2e56a5f72dfb6c4f90a3bf8728f7667d52f13bee77f778e5b` |
| `canary/two-step.html` | `acd91fcc2d8a10460b047c1ce236a64b227d69d32c17fbc8089decd89e846cf7` |

Version 0.1.0 does not yet pass the canary suite: the two-step and icon-only patterns fail. The harness is expected to change before data collection. Each changed version is recorded in §10 with its hashes and what changed, and every data record states the harness version that produced it. The classification dictionary may not change once data collection has begun.

Requirements that must be satisfied before any test counts as data:

1. **Isolation proof passes.** A fresh profile observes zero cookies, storage, caches and service workers; a deliberately reused profile is detected as contaminated; a clean control page yields zero consent-requiring cookies.
2. **Environment assertions pass.** Timezone is `Europe/London` with the correct seasonal offset; locale is `en-GB`; the profile is empty at launch; the cookie jar is empty at launch. Failure aborts the run rather than the test.
3. **One browser process per test**, with a throwaway profile directory deleted on exit.
4. **Headed execution.** Headless user agents are detectable and alter consent-platform behaviour.

---

## 5. Procedure, per site

1. Assert environment; record fingerprint, egress IP, UTC timestamp.
2. Navigate; settle; capture all cookies including HttpOnly and partitioned third-party, all storage, the request log with initiator stacks, and a screenshot.
3. Identify the consent platform from network, globals and cookie names.
4. Record every acceptance and refusal affordance: label, geometry, font size, colour, DOM order, frame, and whether it is on the first layer.
5. Refuse using the platform's programmatic interface where one exists; otherwise activate the located control. Record which method was used.
6. Reload; capture state.
7. Where a consent-requiring cookie persists, delete **only** those cookies, leaving the recorded refusal intact, reload once, and observe whether they return.
8. Emit one record per site, plus HAR and screenshots.

Three runs per site, on at least two dates, from at least two network vantage points, across at least two browser engines.

---

## 6. Outcome measures

**Primary.** Proportion of eligible sites with at least one `consent_required` cookie present pre-choice, with a 95% Wilson score interval.

**Secondary.**

- proportion offering any refusal route; proportion offering it on the first layer
- symmetry ratio of refusal to acceptance control area, and the proportion below 0.6
- proportion with pre-ticked legitimate-interest toggles
- proportion where a refusal was followed by `never_removed` or `re_set_after_refusal`
- instrument sensitivity and specificity, from the canary controls

- proportion offering granular choice by purpose, and the number of distinct purposes offered
- proportion identifying the third parties that receive data, within the consent interface or the policy it links to
- proportion where the label on a control does not match its effect — for example a control presented as "strictly necessary" or "close" that results in a consent-requiring cookie being written

**Reported but not treated as compliance measures.** Counts of tag-management and analytics requests; presence of a banner. These describe the sample and carry no legal inference.

### 6.4 Relation to the regulator's own measurement

The ICO tested the UK's top 1,000 websites against three criteria and reported the outcome in December 2025: 979 of 1,000 met its compliance checks at the time of their most recent test, of which 415 passed without intervention and 564 changed practice after the regulator made contact, including 17 preliminary enforcement notices. Twenty-one remained non-compliant. Secondary commentary reports that by April 2026 the figure had reached 99%. Neither figure has been published with site-level data.

The three criteria, and where this protocol addresses each:

| ICO criterion | This protocol |
|---|---|
| Non-essential advertising cookies stored before the user could choose | Primary outcome; `pre_choice` phase |
| Rejecting as easy as accepting | Symmetry ratio, first-layer availability, clicks to refuse |
| Non-essential advertising cookies placed despite non-consent | `never_removed` and `re_set_after_refusal` verdicts; §5 step 7 |

The ICO's April 2026 guidance adds four expectations of the consent mechanism itself, measured here as secondary outcomes: refusal as easy as acceptance; granular choice by purpose; identification of all third parties receiving data; and a mechanism that functions exactly as presented, without pre-consent firing or misleading design.

**What cannot be compared, and why.** The published 979/1,000 and 99% figures are joint pass rates across three criteria, for a different population (the 1,000 highest-traffic UK sites), measured by the regulator using a method not published in detail. They are not the prevalence of pre-consent storage. This study's primary figure is a single-criterion prevalence on a different population.

Accordingly:

- no numerical comparison with the regulator's figures will be made, and no ratio or multiple derived from them;
- any reference to the benchmark is directional only, and carries the date, the population and the criterion it refers to;
- where the study reports a joint pass rate across all three criteria for comparability, it is labelled an approximation to the regulator's measure, not the same measure.

---

## 7. Analysis plan

- Proportions with Wilson score intervals. No normal approximation.
- No hypothesis tests for descriptive proportions; no p-values.
- Per-site replication reported as agreement across runs, not collapsed to a majority vote. Sites that disagree across runs are reported as variable, with the run-level detail.
- Instrument error reported alongside every primary figure: sensitivity from the planted-violation canary, specificity from the clean control, and precision and recall against a hand-labelled benchmark of at least 40 sites.
- The reference site `REF01` (§3) is reported in every run as observed against expected, cookie by cookie. A mismatch is reported as an instrument error, not as a finding about the site.
- Sensitivity analysis: primary figure recomputed (a) excluding `unclassified` cookies; (b) excluding sites where the refusal method was heuristic rather than programmatic; (c) treating `statistical` cookies as `consent_required`, which gives an upper bound for sites whose analytics may not meet the para 5 conditions (§2); and (d) treating `googletagmanager.com` cookies as `unclassified`.
- All denominators stated. `unreadable` and `blocked` reported separately from `no banner`.

---

## 8. Falsifiers

The thesis that the long tail of UK websites shows materially different consent behaviour from the regulator-tested top 1,000 would be contradicted by:

- a primary proportion of pre-consent storage at or near zero across a probability sample of at least 50 sites; or
- a refusal-symmetry profile statistically indistinguishable from the top-1,000 benchmark; or
- instrument sensitivity below 90% on the canary suite, which would invalidate the measurement rather than the thesis.

---

## 9. Ethics and legal position

- No personal data is collected. Observations concern organisations and their public websites.
- No authentication, no form submission, no personal accounts, no rate that would constitute a denial-of-service. Requests are throttled.
- **No organisation in the frame is named** in this record or in any output of the study. The only named site is the author's own reference site (§3), which is outside the frame. Sites are identified only by pseudonymous site ID. Fields that would identify a site are withheld from published data: URL, landed URL, page title, first-party cookie domains, banner text and any other site-specific text, screenshots and HAR files. First-party cookie domains are published as `first-party`; third-party domains, such as `doubleclick.net`, are kept.
- Sites are described only by observable technical events on a stated date. **No statement is made that any organisation has contravened PECR**; that determination is for the regulator.
- Any decision to name an organisation would be recorded in §10 as an amendment before publication. The organisation would first be given notice and a documented opportunity to respond, and any response would be published alongside.
- The study is not legal advice and does not purport to be.

---

## 10. Amendments and deviations

| Date | Section | Change | Reason |
|---|---|---|---|
| — | — | — | — |

---

## 11. Data and code availability

Data, codebook, validation results and the measurement harness are deposited with DOIs and cross-referenced. Raw artefacts (HAR files, screenshots) identify the sites tested, so they are not deposited publicly. They are kept privately with SHA-256 checksums, and the checksums are published so that the artefacts can be shown to be unaltered if they are ever made available for verification. The retention period is stated with the dataset.

---

## 12. References

Primary sources, with the date on which each was relied upon.

1. **Privacy and Electronic Communications (EC Directive) Regulations 2003**, regulation 6 (storage of and access to information).
2. **Data (Use and Access) Act 2025**, section 112 and Schedule 12 (inserting Schedule A1 into PECR: exceptions for statistical, appearance and emergency-assistance purposes), and section 115 and Schedule 13 (enforcement). Commenced 5 February 2026 by the Data (Use and Access) Act 2025 (Commencement No. 6) Regulations 2026.
3. **Information Commissioner's Office, Guidance on the use of storage and access technologies**, finalised 29 April 2026. <https://ico.org.uk/for-organisations/direct-marketing-and-privacy-and-electronic-communications/guidance-on-the-use-of-storage-and-access-technologies/>
4. **Information Commissioner's Office, "ICO action secures increased cookie compliance, giving millions stronger control over their personal information online"**, 4 December 2025. <https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2025/12/ico-action-secures-increased-cookie-compliance/> — source for the 979 of 1,000 figure, the three testing criteria, the 415 / 564 / 17 / 21 breakdown, and the statement that testing of the top 1,000 continues.
5. **Defamation Act 2013**, section 2 (truth).
6. Secondary: commentary reporting a 99% pass rate by April 2026, treated as unverified because no site-level data has been published. Cited for context only; not used in any calculation.

### Note on the regulatory baseline

The benchmark against which this study is set moved during 2026, and may move again. Two changes affect interpretation:

- The exceptions in Schedule A1 mean some cookies that required consent before 5 February 2026 no longer do, provided the conditions are met. Any comparison with data collected before that date is a comparison across a change in law, not merely a change in behaviour.
- The ICO has consulted on models permitting limited advertising without consent where privacy risk is low. If that becomes law, the population of `consent_required` cookies changes again.

The study therefore reports the legal baseline in force on the date of each run, and does not pool runs across a change in baseline.
