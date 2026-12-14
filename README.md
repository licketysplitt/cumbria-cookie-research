# Website Cookie Research for Cumbria

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25191204.svg)](https://doi.org/10.5281/zenodo.25191204) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

This study measures what the websites of 207 prominent organisations based in or operating in Cumbria do with cookies and similar technologies:

- before a visitor makes any choice
- after a visitor refuses

Organisations are anonymised. The study reports measurements, not legal judgements.

## Project Lead

| Field | Detail |
|---|---|
| Name | Oliver Michael Warnes |
| Role | Project Lead; founder of Web Industry Ltd |
| Based in | Carlisle, Cumbria, United Kingdom |
| ORCID | [0009-0008-1692-2436](https://orcid.org/0009-0008-1692-2436) |
| Companies House | [Officer appointments](https://find-and-update.company-information.service.gov.uk/officers/C3vFbhDx-FOtnrgXRbiud69UGfg/appointments) |
| Website | [oliverwarnes.co.uk](https://oliverwarnes.co.uk) |

## Organisation

| Field | Detail |
|---|---|
| Name | Web Industry Ltd |
| Company number | [05666460](https://find-and-update.company-information.service.gov.uk/company/05666460) (Companies House) |
| Incorporated | 5 January 2006 |
| Registered office | Arkle House, 31 Lonsdale Street, Carlisle, CA1 1BJ, United Kingdom |
| Telephone | +44 1228 587045 |
| Website | [webindustry.co.uk](https://webindustry.co.uk) |

## Pre-registration

The protocol was published on Zenodo before any data was collected under it.

- **Cite this:** [10.5281/zenodo.25191204](https://doi.org/10.5281/zenodo.25191204). This is the concept DOI, which covers all versions.
- **Registration date:** version 1.0, [10.5281/zenodo.25191205](https://doi.org/10.5281/zenodo.25191205), published 14 December 2026. Cite this one when the claim is that the protocol was fixed before the data was collected.

Citation metadata is in [CITATION.cff](CITATION.cff).

## Contents

| Path | What it is |
|---|---|
| `harness.py`, `run.py` | Measurement harness, version 0.1.0. Its SHA-256 hashes are fixed in §4 of the pre-registration. |
| `canary/` | Test pages whose cookie behaviour is known in advance |
| `reference/REF01-expected.md` | Expected behaviour of the reference site, webindustry.co.uk, which is outside the sample |
| `deposit/preregistration/` | The exact files deposited on Zenodo. **Do not edit**: they must keep matching the published record. |
| `SPEC.md`, `CLAIMS.md`, `CAVEATS.md` | Instrument specification, standards of proof, known defects |
| `ZENODO.md` | The deposit plan |
| `sites.example.csv` | Example input for `run.py`: the control site and the reference site. Copy it to `sites.csv` to run. The real site list is never committed. |
| `private/` | The site list and its key. **Never publish or upload.** It is listed in `.gitignore`. |

## Licence

The code is MIT-licensed ([LICENSE](LICENSE)). The documents in `deposit/preregistration/` are CC BY 4.0, as published on Zenodo.

## Author

Oliver Warnes, Web Industry Ltd. ORCID [0009-0008-1692-2436](https://orcid.org/0009-0008-1692-2436).
