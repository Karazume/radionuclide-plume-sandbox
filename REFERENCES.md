# Source register

Every literature-derived value in `src/plume_sandbox/data/` cites one of the IDs below at its
definition. The machine-readable copy is `src/plume_sandbox/sources.py`; `tests/test_provenance.py`
checks that both list the same IDs. All documents were read on **2026-10-28**.

Status key: **verified** = value read directly from the cited page (for scanned or garbled pages,
from a rendered page image); **design choice** = chosen for this project and labelled as such;
**unresolved** = could not be settled with accessible sources.

## Documents

| ID | Citation | URL / identifier |
|---|---|---|
| `LNHB-I131` | LNE-LNHB/CEA, *Table de Radionucléides: I-131* (DDEP recommended data). Evaluators V. Chisté, M. M. Bé; dated 13/11/2001 – 20/1/2014. | http://www.lnhb.fr/nuclides/I-131_tables.pdf |
| `LNHB-CS137` | LNE-LNHB/CEA, *Table de Radionucléides: Cs-137* (DDEP recommended data). Evaluator S. Leblond; dated 02/12/2021 – 18/07/2023. The table asks to be cited as X. Mougeot et al., *Metrologia* 62 (2025) 029002. | http://www.lnhb.fr/nuclides/Cs-137_tables.pdf; doi:10.1088/1681-7575/adb9de |
| `BIPM-5-V4` | M.-M. Bé, V. Chisté, C. Dulieu, E. Browne, V. Chechev, N. Kuzmenko, F. Kondev, A. Luca, M. Galán, A. Pearce, X. Huang, *Table of Radionuclides (Vol. 4 – A = 133 to 252)*, Monographie BIPM-5, BIPM, Sèvres, 2008. ISBN 92-822-2230-6. | https://www.bipm.org/documents/20126/53814638/Monographie+BIPM-5+-+Volume+4+%282008%29.pdf/8cc59fdf-b966-81d7-7ce0-1d4ca78af5c9 |
| `ICRP-119` | ICRP, 2012. *Compendium of Dose Coefficients based on ICRP Publication 60*. ICRP Publication 119. Ann. ICRP 41(Suppl.). | https://www.icrp.org/docs/p%20119%20jaicrp%2041(s)%20compendium%20of%20dose%20coefficients%20based%20on%20icrp%20publication%2060.pdf |
| `HANNA-1982` | S. R. Hanna, G. A. Briggs, R. P. Hosker, Jr., *Handbook on Atmospheric Diffusion*, DOE/TIC-11223 (DE82002045), Technical Information Center, U.S. Department of Energy, 1982. ISBN 0-87079-127-3. | OSTI ID 5591108, https://www.osti.gov/biblio/5591108 |
| `ISC3-V2-1999` | U.S. EPA, *User's Guide for the Industrial Source Complex (ISC3) Dispersion Models for use in the Multimedia, Multipathway and Multireceptor Risk Assessment (3MRA) for HWIR99, Volume II: Description of Model Algorithms*. DRAFT, June 30, 1999. Prepared by Pacific Environmental Services, Contract 68-D7-0002. | https://archive.epa.gov/epawaste/hazard/web/pdf/s0528.pdf |

## Values used

| Quantity | Value as printed | Implemented (SI) | Source and exact locator | Applicability / assumptions | Status |
|---|---|---|---|---|---|
| I-131 half-life | 8,0233 (19) d | 693 213.12 s (× 86 400 s/d) | `LNHB-I131` p. 1, §2 Nuclear Data | Physical half-life | verified |
| Cs-137 half-life | 30,018 (22) a | 947 275 801.9 s (× 365.242198 d/a × 86 400 s/d) | `LNHB-CS137` p. 1, §2 Nuclear Data | Physical half-life | verified |
| Year used by LNHB/DDEP | 1 year = 365.242 198 days = 31 556 926 seconds | 365.242198 d | `BIPM-5-V4` Introduction (English), PDF p. 12 | Stated for the 2008 monograph; assumed to apply to the later web tables, which do not restate it | verified (assumption noted) |
| Day | — | 86 400 s | Unit as used with the SI; consistent with `BIPM-5-V4` (365.242198 × 86 400 rounds to 31 556 926 s, tested) | — | unit definition |
| Progeny | I-131 → Xe-131 levels incl. Xe-131m; Cs-137 → Ba-137, 94.57 (26) % via 661.657 keV level (Ba-137m) | Not transported | `LNHB-I131` §1; `LNHB-CS137` §1–2 | Progeny are omitted from atmospheric transport | verified (descriptive) |
| Inhalation coefficient, I-131, adult public, AMAD 1 µm | F 7.4E−09, M 2.4E−09, S 1.6E−09 Sv/Bq | same | `ICRP-119` Table G.1, p. 101, Adult column | Committed effective dose, ICRP 60 basis; 50-year integration for adults (Glossary, p. 9) | verified (page image checked) |
| Inhalation coefficient, I-131 vapours, adult public | CH₃I 1.5E−08, I₂ 2.0E−08 Sv/Bq (Type V) | same | `ICRP-119` Table H.1, p. 122, Adult column | As above, for soluble/reactive gases and vapours | verified (page image checked) |
| Inhalation coefficient, Cs-137, adult public, AMAD 1 µm | F 4.6E−09, M 9.7E−09, S 3.9E−08 Sv/Bq | same | `ICRP-119` Table G.1, p. 102, Adult column | As above | verified (page image checked) |
| Default absorption type | — | Type F for I-131 and Cs-137 | By analogy with `ICRP-119` Table E.1, p. 67 (workplace: iodine and caesium "All compounds" Type F) | ICRP's public defaults (Publ. 71/72) not accessible | design choice |
| Adult breathing rate | 22 m³ daily air intake, averaged over 24 h | 2.546 × 10⁻⁴ m³/s (÷ 86 400) | `ICRP-119` ¶(5), p. 14 | Reference adult member of the public, 24-h activity mix; user override allowed and labelled | verified |
| σy, σz, open country (rural), classes A–F | Table entries a·x(1 + b·x)^p | same, x and σ in m | `HANNA-1982` Table 4.5, p. 30, "Open-Country Conditions" | Formulas recommended by Briggs (1973) | verified (page image checked) |
| σy, σz, urban, groups A–B, C, D, E–F | Table entries a·x(1 + b·x)^p | same, x and σ in m | `HANNA-1982` Table 4.5, p. 30, "Urban Conditions" | Based on McElroy and Pooler (1968), St. Louis (`HANNA-1982` p. 30 text). Not evidence of validity for Singapore | verified; see discrepancy below |
| Supported downwind range | 10² < x < 10⁴ m | 100 m ≤ x ≤ 10 000 m | `HANNA-1982` Table 4.5 title | End points included (design choice); outside the range results are "unavailable" | verified |
| Near-source caution | "concentrations at receptors less than 100m from a source may be suspect" | consistent with the 100 m lower limit | `ISC3-V2-1999` p. 1-16 | Stated for the urban Briggs functions | verified |
| Minimum wind speed | "The stack height wind speed, us, is not allowed to be less than 1.0 m/s." | inputs below 1.0 m/s rejected | `ISC3-V2-1999` p. 1-5 | ISC3 raises lower speeds to 1.0 m/s; this package rejects them instead | verified (rule); handling is a design choice |

## Software (not scientific sources)

| Component | Version | Licence | Use |
|---|---|---|---|
| NumPy | 2.5.4 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 (package metadata) | numerical core |
| FastAPI / Starlette / Uvicorn | 0.143.0 / 1.10.0 / 0.54.0 | MIT / BSD-3-Clause / BSD-3-Clause | HTTP API |
| contourpy | 1.4.0 | BSD-3-Clause | dose contour lines from the ground grid |
| scikit-image | 0.26.0 | BSD (OSI-approved BSD licence, per package metadata) | marching-cubes isosurfaces |
| three.js | 0.186.1 (vendored) | MIT | 3D rendering |
| plotly.js | 4.1.2 (vendored) | MIT | 2D charts |

Exact versions of every Python package are pinned in `requirements-lock.txt`.

## Discrepancies and open items

1. **Urban E–F σz.** `HANNA-1982` Table 4.5 prints `0.08x(1 + 0.00015x)^-1/2`; `ISC3-V2-1999`
   Table 1-4 (p. 1-20), which attributes the same formulas to Briggs via Gifford (1976), prints
   `0.08x(1 + 0.0015x)^-1/2`. All other urban entries agree. The original Briggs (1973) report
   (ATDL Contribution 79) could not be located. The package uses `HANNA-1982` and flags every
   urban E/F result with a warning. The two forms differ by a factor of about 2.5 at 10 km.
2. **Newer dose coefficients.** ICRP Publication 158 (2024), *Dose Coefficients for Intakes of
   Radionuclides by Members of the Public: Part 1*, covers iodine and caesium and replaces the
   Publication 56 series, but is paywalled. The ICRP 60-based values of `ICRP-119` are used.
3. **ICRP half-lives.** `ICRP-119` Table G.1 prints T½ = 8.04 d (I-131) and 30.0 y (Cs-137), the
   values ICRP used to compute its coefficients. Transport here uses the newer DDEP values.
4. **ISC3 edition.** Only the 1999 draft (3MRA) edition of ISC3 Volume II was retrievable; the
   final EPA-454/B-95-003b was not.
5. **Copyright.** ICRP states that it retains copyright on its publications. This project
   reproduces only individual cited values. This is a note, not legal advice.
