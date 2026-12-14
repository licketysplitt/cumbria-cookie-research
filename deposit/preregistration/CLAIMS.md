# What this project can and cannot prove

Companion to `SPEC.md`. This note fixes the standard of proof for each class of claim, so that the report never asserts more than the evidence carries.

---

## 1. The standard is wrong for the subject

"Beyond reasonable doubt" is the criminal standard. It applies to a criminal charge against a specific defendant, decided by a court, on the whole of the evidence, after adversarial testing.

Cookie contraventions are not criminal offences. A breach of regulation 6 of PECR is a regulatory matter enforced by the ICO through monetary penalty notices under the DPA 2018 powers that came in on 5 February 2026. The applicable standard is the civil one.

| Proceeding | Standard | Who applies it |
|---|---|---|
| Criminal | Beyond reasonable doubt | Criminal court |
| ICO regulatory action | Balance of probabilities, then enforcement discretion | ICO |
| Defamation, if you publish and name a business | Balance of probabilities; truth under s.2 Defamation Act 2013 | Civil court |
| Academic or journalistic publication | Whatever the editor will defend | You |

A report cannot be "beyond reasonable doubt" in the way a verdict is, because the standard is applied by someone else, to your work, after they have tried to demolish it. You do not achieve the standard. You build work that survives the attempt.

That reframing is useful, because survivability is testable and a verdict is not.

---

## 2. Why the project cannot reach it even in principle

Four structural reasons. None is a criticism of the method; each is a property of the question.

**An episode cannot establish a disposition.** "This site sets marketing cookies before consent" is a claim about what the site does. One visit is evidence about what happened once. The observation is equally consistent with an A/B test, a deploy during the run, a geo-variant, a stale CDN edge, a tag that fires only for returning visitors, or a race in the consent platform. Replication narrows this; it does not close it.

**The instrument's error rate is not zero, and until recently it ran in the wrong direction.** The detector found no reject control on the two-step and icon-only canaries. Two-step is the most common compliant pattern on the web. So the current instrument manufactures non-compliance. You cannot exceed the reliability of the instrument, and a claim that over-reports violations is worse than no claim.

**Some confounders are unobservable from the client.** Server-side state keyed to IP or fingerprint cannot be cleared or inspected. It can be bounded by replication; it cannot be eliminated.

**The construct is partly undecidable from outside.** Since Schedule A1, the legal route depends on purpose, not on cookie name. Whether a given analytics cookie is "statistical" turns on whether its data is used solely to improve the service and is not shared for a third party's own purposes — which depends on the site's configuration and contracts, neither of which is visible from a browser. For some cookies, the honest classification is "cannot be determined from the client".

---

## 3. What you can prove, and to what standard

Three tiers. Only the first two are yours.

### Tier 1 — Event claims. Provable beyond reasonable doubt.

Narrow, dated, replicated, causally attributed, artefact-backed.

> On 18 November 2026 at 14:22:07 UTC, on a clean profile with no prior state, clicking the control labelled "Strictly necessary" caused `_fbp` to be written to `.example.co.uk` within 380ms. The HAR records the initiator as `connect.facebook.net/en_US/fbevents.js`. This reproduced on three of three visits across two dates and two engines.

Standard achievable: yes. Replication plus causal attribution plus artefacts plus a second method. This is as close to certainty as a client-side observation gets, because it is a claim about an event rather than a disposition.

### Tier 2 — Rate claims. Provable to a scientific standard, not a legal one.

> On 34 of 205 sites tested, a consent-required cookie was present before any choice was offered. The 95% confidence interval is 11.5% to 21.7%. The instrument detected 100% of planted violations and produced 0 false positives across N control runs. Sites were selected by [stated method].

Standard achievable: defensible, provided the sample is described, the interval is reported, the instrument's error rate is published, and the tense is "at the time of testing". Not achievable beyond reasonable doubt, and not required.

### Tier 3 — Legal conclusions. Not yours to reach.

> Example Ltd is in breach of regulation 6 of PECR.

Do not write this. You can evidence storage, the absence of a choice in your session, and the absence of an exemption signal. You cannot evidence the absence of consent across the population, or the site's configuration. State facts and let a regulator or a solicitor draw the conclusion.

---

## 4. Borrow the regulator's own wording

The ICO's published formulation is instructive:

> "979 of the top 1,000 websites met the ICO's compliance checks at the time of their most recent test."

Note what it does not say. Not "are compliant". Not "breached the law". It says *met our checks*, and *at the time of their most recent test*. Two qualifiers, both doing load-bearing work: one names the instrument, the other fixes the moment.

Adopt the same shape. It is defensible precisely because it is narrow, and a narrower claim is harder to attack than a broader one that happens to be true.

---

## 5. What would make the work survivable

- Three runs per site, on two dates, from two vantage points, across two engines. Agreement is strong evidence; disagreement is a finding about variability.
- Causal attribution: initiator stack, timestamp, HAR, screen recording.
- A second, independent method applied blind to the automated result.
- Instrument error measured against a labelled benchmark, reported per consent platform and per banner pattern.
- A documented right of reply for any named organisation, with the reply published.
- Pre-registration of the protocol, the definitions and the falsifier.
- Hashes and immutable storage for every artefact.

Even with all of that, the claim you can defend is "this event occurred, reproducibly". Not "this organisation is unlawful".

---

## 6. The practical decision

The question is not whether the project can be proved beyond reasonable doubt. It is which claims you are willing to defend, to whom, and with what exposure.

Given that the current instrument manufactures non-compliance on the most common compliant banner pattern, publishing a named league table now would be indefensible — not because the underlying behaviour is innocent, but because you could not show that your own reading was right on any individual row.

Sequence that works: fix the adapter layer, measure the error rate, replicate, then publish event claims and rates with intervals. Never publish legal conclusions.
