# Deposit contents

This folder is a pre-registration record. It must be deposited **before** any data is collected under the protocol. Exploratory data collected earlier is disclosed in §0 of `PREREGISTRATION.md`.

| File | Purpose |
|---|---|
| `PREREGISTRATION.md` | The protocol, the disclosure of prior data, definitions, sampling rules, analysis plan and falsifiers |
| `frame-commitment.csv` | The sampling frame, anonymised: 207 site IDs, each with a keyed hash of its URL. The URLs themselves are not deposited |
| `SPEC.md` | The instrument specification |
| `CLAIMS.md` | The claim ladder and standards of proof |
| `CAVEATS.md` | Known defects and their direction of bias, including those of the exploratory runs |
| `metadata.json` | Record metadata in the shape Zenodo's deposit form expects |
| `CHECKS.txt` | SHA-256 of every file, generated at packaging time |
| `LICENSE` | CC BY 4.0 |

## How to deposit

1. Reserve a DOI in Zenodo before publishing, so the DOI can be cited in the accompanying software and dataset records.
2. Resource type: **Publication → Pre-registration** (or **Other** if unavailable).
3. Upload every file in this folder, including `CAVEATS.md`, which holds the defect list referred to in §0.
4. Paste the `description` from `metadata.json` into the description field, and add the keywords.
5. Publish. Record the DOI and the publication timestamp.
6. Cite the DOI in every subsequent record, and in the dataset's `related_identifiers`.

## What this record is for

It fixes a date. Every methodological claim in the eventual findings — that the definitions were chosen before the data, that the analysis plan was not fitted to the results, that the falsifiers were stated in advance — depends on that date being independently verifiable rather than asserted.

## What it deliberately excludes

No results, no counts, no preliminary findings. A pre-registration that reports results is not a pre-registration. The exploratory runs are named in §0 so that a reader knows what the author had already seen. Their figures are not reproduced in the protocol. `CAVEATS.md` quotes some of them when describing defects.

## Before depositing

- [x] Author name and ORCID filled in
- [x] Sampling frame fixed in §3, with its date, as a hash commitment. The URL list and key stay in `cookie-audit/private/` and are **never uploaded**
- [x] Organisations in the frame anonymised, with identifying fields withheld (§9, §11). The only named site is the author's own reference site, webindustry.co.uk (§3)
- [x] Source of the 207-site list stated in §3 ("How the list was assembled")
- [x] §3 states that no site was chosen because of its cookie practice
- [x] Inclusion rule widened in §3 to organisations based in, or operating in, Cumbria
- [x] Harness version and file hashes recorded in §4 (no git repository, so SHA-256 replaces a commit hash)
- [x] Definitions checked against the vendor dictionary in the codebase. Classification order, prefix rules and judgement calls are now declared in §2, and the Hotjar `_hjSession_` prefix bug is fixed in `harness.py`
- [x] Publication date in `metadata.json` set to the deposit day, 18 December 2026 (change it if you deposit on a different day)
- [x] Legal review of §2 and §9: not obtained, by the author's decision, because no organisation is named (§9)
- [x] `CHECKS.txt` regenerated after the final edit (regenerate again if anything changes)
