# Zenodo deposit plan

Assessment date: 18 November 2026

---

## 1. Zenodo is not a quality filter

Its deposit policy is deliberately permissive:

- all fields of research, all types of research artefact, **any stage of the research lifecycle**
- all formats allowed, "even preservation unfriendly"
- anyone may deposit, provided they hold the rights
- 50 GB per record
- no scientific review; "all information is provided as-is"

So "good enough for Zenodo" is not a meaningful bar. Almost anything is good enough for Zenodo. The bar that matters is the one implied by what Zenodo does to your work: it gives it a DOI, a date, and permanence.

That cuts both ways:

- **A DOI is a timestamp you cannot be accused of backdating.** For a pre-registration, that is worth more than any amount of methodological prose.
- **A DOI is also irreversible.** Withdrawal leaves a tombstone with the DOI and URL retained. Revising means publishing a new version; the old files stay in the record. A known defect frozen at v1 remains visible for the life of the repository, which is CERN's lifetime.

The question is therefore not "will it pass". It is "what am I willing to have permanently citable".

---

## 2. The right first deposit is the protocol, not the findings

Deposit the pre-registration before collecting data, as its own record, and cite its DOI in the dataset.

This is the single highest-value use of Zenodo for this project, because it converts "we planned this in advance" — an assertion — into "here is a DOI dated before the run" — a fact. Everything in `CLAIMS.md` about pre-registration only works if the date is independently verifiable. Zenodo supplies exactly that, for free, in an afternoon.

Contents of the pre-registration record:

- the protocol (`SPEC.md`)
- the claim ladder and the standards of proof (`CLAIMS.md`)
- the definitions: what counts as a consent-required cookie, and the mapping to Schedule A1 routes
- the site selection method and the frame, including the deduplication rules
- the falsifier: what result would disprove the thesis
- the analysis plan: which numbers will be reported, with intervals, and which will not
- the harness version and commit hash that will be used

That record can be deposited **this week**. It does not depend on any of the outstanding defects being fixed, because it describes intent rather than results.

---

## 3. What a findings dataset needs

Two records, cross-referenced by related identifiers.

### Record A — Software

| Field | Value |
|---|---|
| Resource type | Software |
| Title | Cookie audit harness: isolation-first, local-first browser measurement |
| Version | semantic, e.g. 1.0.0 |
| Licence | MIT or Apache-2.0 |
| Files | harness, canaries, `requirements.txt` with pinned versions, `Dockerfile`, `README.md` |
| Related | *is supplement to* the dataset; *is documented by* the protocol record |

The Dockerfile matters more than it looks. Zenodo explicitly makes "no promises of usability and understandability of deposited objects over time", so reconstructability is your problem, not theirs. A pinned image digest and a browser version string are what let someone else re-run this in five years.

### Record B — Dataset

| Field | Value |
|---|---|
| Resource type | Dataset |
| Title | Pre-consent cookie behaviour on 207 Cumbrian websites, November 2026 |
| Creators | with ORCID |
| Licence | CC BY 4.0 for the data; CC0 for metadata is automatic |
| Files | see manifest below |
| Related | *is supplemented by* the software; *cites* the pre-registration DOI |

File manifest:

```
README.md                  entry point: what this is, how to use it, known limits
method.md                  the protocol as executed, with deviations from pre-registration
codebook.md                every field, type, allowed values, and the classification rules
data/records.jsonl         one record per site, all phases
data/records.csv           flat export for people who do not write code
data/cookies.csv           one row per cookie observation
validation/canary.json     sensitivity and specificity results
validation/labelled.csv    hand-labelled benchmark, with the labels
validation/agreement.json  cross-engine and cross-run agreement
artefacts/har/             network archives, or a documented sample plus checksums
artefacts/screens/         screenshots per phase
CHECKSums.txt              SHA-256 for every file
LICENSE
```

### The codebook is the part people skip and the part that decides reusability

Every field needs a definition, a type, and its permitted values. In particular:

- `route` must enumerate `strictly_necessary | statistical | appearance | consent_required | unclassified`, with the Schedule A1 paragraph cited for each
- `verdict` must enumerate `clean | never_removed | re_set_after_refusal | no_reject_control | not_tested`
- `status` must distinguish `ok | unreadable | blocked | error`, because "unreadable" and "no banner" are different findings and conflating them inflates the rate

Without this, the dataset is a dump rather than a dataset, and the reviewer's first question — "what does `unclassified` mean and how many are there?" — has no answer.

---

## 4. Gap list before the findings dataset is deposit-worthy

Current state assessed against what the deposit implies:

| Requirement | Status | Note |
|---|---|---|
| Protocol fixed and timestamped | **not done** | Can be done now; highest value |
| Isolation proved | done | `run.py prove` passes |
| Instrument error measured | **not done** | Two-step and icon-only canaries currently fail; no labelled benchmark |
| Replication | **not done** | One run per site |
| Causal attribution | partial | Initiator stacks captured; not yet used in the analysis |
| Codebook | **not done** | Field names exist, definitions do not |
| Reproducible environment | partial | No Dockerfile or pinned lockfile yet |
| Legal/ethical statement | **not done** | Needed for named organisations |
| Right of reply | **not done** | Required before naming anyone |
| Versioning plan | **not done** | v1 pilot, v2 full run, v3 re-test |

The November dataset as it stands cannot be deposited as findings, because it was collected with a method that has a known false-negative in the direction of over-reporting non-compliance, and with no measured error rate. Depositing it would freeze that defect into a citable record with your name on it.

---

## 5. Sequence

1. **This week** — deposit the pre-registration. Fix the DOI. Cite it everywhere afterwards.
   **Published 14 Dec 2026.** Concept DOI (all versions, use for general citation): [10.5281/zenodo.25191204](https://doi.org/10.5281/zenodo.25191204). Version 1.0 DOI (use when citing the registration date, and as `cites` in the dataset's and software's `related_identifiers`): [10.5281/zenodo.25191205](https://doi.org/10.5281/zenodo.25191205). The deposited `metadata.json` says 2026-12-18, a form helper left over from planning; the record's publication date, 2026-12-14, is the date that counts (protocol header). Note this in §10 with the next amendment.
2. **Next** — build the adapter layer; run the canary suite until all patterns pass; label 40 real sites by hand; publish precision and recall per consent platform.
3. **Then** — run the pilot (20 sites, three runs, two dates). Deposit as dataset v1 with the validation results. This is the record that establishes the instrument is trustworthy.
4. **Then** — the full run. Deposit as v2.
5. **Then** — re-test after six months. Deposit as v3. The delta is the finding nobody else has.

---

## 6. Two things Zenodo will not do for you

**It is not peer review.** A DOI signals "deposited", not "validated". If the ambition is credibility rather than citability, the sequence is Zenodo for the timestamp and permanence, then a journal or conference for review. Depositing on Zenodo does not substitute for the second step, and readers who know the difference will not treat it as one.

**It will not protect you from a defamation claim.** Zenodo's scope requires that content not violate privacy or copyright; it does not review whether a characterisation of a named business is substantially true. Naming organisations in a dataset is not a privacy issue — companies are not data subjects — but calling one unlawful is a legal risk that attaches to you, on a record that cannot be withdrawn without leaving a tombstone.

State measurements and dates. Leave the verdicts to the regulator.
