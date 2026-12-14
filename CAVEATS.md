# Caveat register

Every known limitation, in one place, with the direction in which it pushes the headline number.

**Direction key:** ↑ inflates the finding (makes the sample look worse) · ↓ deflates it · ↔ neutral or unknown.

**Read this first.** The register exists because a caveat list that only names limitations is decoration. What matters is which way each one pushes the number, so a reader can bound the result. Where the direction is unknown, that is stated as unknown rather than guessed.

---

## A. Construct and legal

| # | Caveat | Direction | Magnitude | Status |
|---|---|---|---|---|
| A1 | `consent_required` is a legal classification, not an observable property. It turns on purpose, not on cookie name, and purpose is not visible from the client. | ↑ if over-classified | Unknown; `unclassified` count is the proxy | Mitigated by an explicit `unclassified` category, never silently counted either way |
| A2 | The statistical-purposes exception requires that data is not shared for a third party's own purposes. That condition lives in the site's configuration and contracts. | ↑ | Unknown | **Unresolved.** Some sites scored as violations may be lawfully relying on Schedule A1 |
| A3 | The law changed on 5 February 2026. Data collected before that date is not comparable with data collected after. | ↔ | Structural | Mitigated by recording the legal baseline per run and forbidding pooling across a change |
| A4 | The ICO has consulted on permitting limited advertising without consent. If enacted, the population of `consent_required` technologies changes again. | ↓ (future) | Unknown | Declared; baseline recorded per run |
| A5 | The study observes storage events. It does not determine breach. Any framing as "non-compliant" overreaches the evidence. | ↑ (rhetorically) | — | Mitigated by the claims ladder in `CLAIMS.md`; legal conclusions are out of scope |

## B. Sampling

| # | Caveat | Direction | Magnitude | Status |
|---|---|---|---|---|
| B1 | Convenience sample, not a probability sample. No inference to "Cumbrian websites" is available unless the frame is defined and complete. | ↔ | Decisive for inference | **Unresolved.** Frame still to be fixed in the pre-registration |
| B2 | If the site list was assembled from prior suspicion, the rate estimates suspicion, not prevalence. | ↑ | Potentially large | **Unresolved.** Provenance of the 207 list must be stated |
| B3 | Exclusion of `unreadable` and `blocked` sites is non-random. Bot-protected and commercial sites track more heavily than average. | ↓ | Unknown | Mitigated by reporting exclusions separately from `no banner`; cannot be corrected without weights |
| B4 | Denominator inconsistency: 207 sites, 205 records, 110 in the post-reject denominator. | ↔ | Presentational | Mitigated by stating every denominator; the report must explain each |
| B5 | Deduplication and subdomain merging change the denominator and are judgement calls. | ↔ | Small | Mitigated by publishing the merge log |

## C. Instrument

| # | Caveat | Direction | Magnitude | Status |
|---|---|---|---|---|
| C1 | Banner detection fails on two-step banners (reject behind a preferences layer) and icon-only dismissals. Demonstrated on synthetic canaries. | ↑ | **Large.** Two-step is the most common compliant pattern | **Unresolved.** Adapter layer not built |
| C2 | Vendor dictionary is incomplete. Unrecognised cookies fall into `unclassified` and are not counted as consent-required. | ↓ | Unknown; 8 of 19 cookies unclassified on the test site | **Unresolved.** Dictionary expansion required |
| C3 | Instrument precision and recall have not been measured against hand-labelled ground truth. | ↔ | Unknown | **Unresolved.** 40-site labelled benchmark required |
| C4 | Single fingerprint. Consent platforms may serve different interfaces by device, browser or viewport. | ↔ | Unknown | Partially mitigated by recording the fingerprint hash; diversity not addressed |
| C5 | The November data may have been collected headless. Headless user agents are detectable and alter consent behaviour. | ↔ | Unknown | **Unresolved.** Collection method for the existing data must be documented |
| C6 | Cross-origin iframes that refuse script access, and closed shadow roots, are unreachable. Recorded as "not found". | ↑ | Small | Declared as a coverage gap |
| C7 | Request log capped at 4,000 per site. | ↓ | Small | Raise or sample before the batch |
| C8 | Link decoration and device fingerprinting are out of scope, though both are in the regulator's scope. | ↓ | Unknown | Declared in the pre-registration; the report must not imply otherwise |

## D. Environment and state

| # | Caveat | Direction | Magnitude | Status |
|---|---|---|---|---|
| D1 | Server-side state keyed to IP or fingerprint cannot be cleared or observed. | ↔ | Unknown | Bounded by replication; not eliminable |
| D2 | Egress IP is recorded, not guaranteed. CGNAT and dynamic leases mean it may be shared or reassigned. | ↔ | Unknown | Mitigated by before/after recording and abort-on-change |
| D3 | One visit is one episode. A disposition ("this site sets cookies before consent") is not established by an episode. | ↔ | Structural | Mitigated only by replication across dates, engines and vantage points |
| D4 | A/B tests and deploys move the target mid-run. | ↔ | Unknown | Mitigated by content hashing and flagging changes between runs |
| D5 | Seasonal context: the November run coincided with Black Friday, which changes both banner design and tag deployment. | ↑ | Unknown, plausibly material | Declared; the pre-registration fixes the date window |
| D6 | Rate limiting and bot challenges produce `blocked`, which is non-random (see B3). | ↓ | Unknown | Mitigated by throttling and by reporting `blocked` separately |

## E. Analysis

| # | Caveat | Direction | Magnitude | Status |
|---|---|---|---|---|
| E1 | Single run per site. No variance estimate, so no way to distinguish a stable property from a one-off. | ↔ | Structural | **Unresolved.** Three runs per site required |
| E2 | The November analysis was post hoc. No pre-registration existed when the data was collected. | ↑ (unfalsifiable as presented) | Structural | Cannot be fixed retrospectively; only disclosed |
| E3 | Earlier figures used a normal approximation for confidence intervals; the correct method for proportions is Wilson. 34/205 gives 11.5–21.7% by the former, 12.1–22.3% by the latter. | ↔ | Small | Corrected in the pre-registration; earlier figures must be restated |
| E4 | The four "worst case" sites were selected after inspecting the data. Selection on the outcome. | ↑ | Structural | Mitigated by labelling them illustrative, not representative |
| E5 | No correction for multiple comparisons if subgroup analyses are reported. | ↑ | Unknown | Mitigated by pre-specifying subgroups or reporting none |

## F. Publication and legal

| # | Caveat | Direction | Magnitude | Status |
|---|---|---|---|---|
| F1 | Naming organisations and characterising their conduct risks defamation. Truth is a defence, but the burden is on the publisher. | — | Material | Mitigated by stating measurements and dates only; no verdicts |
| F2 | No right of reply has been established for any named organisation. | — | Material | **Unresolved.** Required before any named publication |
| F3 | Sites change. A finding is true of a date, not of an organisation. | — | Structural | Mitigated by dating every claim and publishing the artefacts |
| F4 | The dataset names businesses. This is not personal data, but reputational exposure attaches to the depositor. | — | Material | Mitigated by the claims ladder; legal review required |

## G. Value and novelty — the caveats that matter most

| # | Caveat | Direction | Magnitude | Status |
|---|---|---|---|---|
| G1 | The measurement has been done before, at larger scale, by the regulator (top 1,000) and repeatedly in the academic literature on consent interfaces. | — | Decisive for novelty | **Unresolved.** Regional replication alone is a low-novelty contribution |
| G2 | The study is descriptive. It offers no theoretical account of why the long tail behaves differently, and no causal identification. | — | Structural | Acceptable for a data paper; disqualifying for a research paper in most venues |
| G3 | The audience is unclear. The ICO does not need it; academic reviewers may find it parochial; local businesses will not read it. | — | Decisive for impact | **Unresolved.** Requires a specific question and a named audience |
| G4 | 207 sites is small for a prevalence claim and large for a case study, which leaves it in an awkward middle. | — | Structural | Mitigated only by a probability frame or by deepening the analysis per site |

---

## Net direction of bias

An honest summary, because this is the question a competent reviewer asks first:

- **Upward pressure** comes mainly from C1 (banner detection false negatives, which manufacture "no reject route"), A1 and A2 (over-classification), and E4 (selection on the outcome).
- **Downward pressure** comes mainly from C2 (the `unclassified` bucket), B3 (exclusion of bot-protected commercial sites), and C8 (out-of-scope technologies).

**The net direction is unknown, and cannot be signed until precision and recall are measured.** That is the single most important sentence in this register. Every published figure should carry it until C3 is closed.

---

## What survives all of this

Strip away everything above and one claim remains, and it is not a small one:

> On a stated date, on a clean profile, with no prior state, loading site X resulted in cookie Y being written, and the network record attributes the write to script Z. Refusing consent did not remove it, and deleting it did not prevent its return.

That is an event, dated, causally attributed, and artefact-backed. It is defensible in public, in front of the organisation concerned, and in front of a lawyer. It is also, on its own, not research — it is evidence.

The gap between evidence and research is a question, a population, an instrument with a known error rate, and an audience. Two of those four are missing.
