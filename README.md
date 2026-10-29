# Radionuclide Plume Sandbox

A tested Python model of how a continuous radioactive release spreads downwind, how much it
decays in transit, and the inhalation dose it would give, with an interactive 3D view.
Every scientific constant is traced to a cited table or page.

**Educational demonstration; not a regulatory-grade assessment or emergency-planning tool.**

Independent portfolio project. It is not endorsed, commissioned or validated by NUS, SNRSI or
any other organisation.

![Demo: real interactions with the running app](docs/img/demo.gif)

## Five-minute review path

1. **This page**: equations, data sources, assumptions and limitations.
2. **[VALIDATION.md](VALIDATION.md)**: 51 reference comparisons, 5 sanity checks, and how
   closely the displayed fields follow the model.
3. **Core code**: [`plume.py`](src/plume_sandbox/plume.py) (plume equation and validity
   handling), [`dispersion.py`](src/plume_sandbox/dispersion.py), and the cited constants in
   [`data/`](src/plume_sandbox/data/).
4. **[REFERENCES.md](REFERENCES.md)**: source register with exact locators and open issues.
5. **[notebooks/validation.ipynb](notebooks/validation.ipynb)**: executed validation notebook.

## Quick start

Tested with Python 3.13 on Windows 11. From the repository root:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install -e . --no-deps
```

| Task | Command |
|---|---|
| Run the synthetic example (concentration and dose at receptors) | `python -m plume_sandbox` |
| Run the tests | `pytest` |
| Start the app, then open http://127.0.0.1:8000 | `uvicorn app.main:app` |
| Regenerate VALIDATION.md | `python scripts/build_validation_md.py` |
| Re-execute the validation notebook | `jupyter nbconvert --to notebook --execute --inplace notebooks/validation.ipynb` |
| Recapture the screenshots and GIF (app running; needs Chrome or Edge) | `pip install -r requirements-demo.txt` then `python scripts/capture_demo.py` |

The physics package alone needs only NumPy (`pip install -e .`). The app runs locally; it is
not deployed anywhere.

## The model

### Gaussian plume with ground reflection

Steady-state, continuous point source over flat ground:

$$
C(x,y,z) = \frac{Q_\mathrm{eff}}{2\pi u \sigma_y \sigma_z}
\exp\!\left(-\frac{y^2}{2\sigma_y^2}\right)
\left[\exp\!\left(-\frac{(z-H)^2}{2\sigma_z^2}\right) + \exp\!\left(-\frac{(z+H)^2}{2\sigma_z^2}\right)\right]
$$

The second exponential in the bracket is the image source that represents total reflection at
the ground. $H$ is the release height entered by the user; no plume rise is added.

### Decay during transit

$$
\lambda = \frac{\ln 2}{T_{1/2}}, \qquad t = \frac{x}{u}, \qquad Q_\mathrm{eff} = Q\, e^{-\lambda t}
\quad (x > 0)
$$

Progeny (Xe-131m from I-131, Ba-137m from Cs-137) are not transported.

### Dispersion widths

Pasquill–Gifford classes A–F, using the formulas recommended by Briggs (1973), as tabulated in
Hanna, Briggs & Hosker (1982), Table 4.5. Every entry has the form
$\sigma = a\,x\,(1 + b\,x)^p$ with $x$ in metres. Urban classes are grouped exactly as in the
source (A–B, C, D, E–F).

| Class | Rural σy | Rural σz | Urban σy | Urban σz |
|---|---|---|---|---|
| A | 0.22x(1+0.0001x)^-½ | 0.20x | 0.32x(1+0.0004x)^-½ | 0.24x(1+0.001x)^½ |
| B | 0.16x(1+0.0001x)^-½ | 0.12x | (as A) | (as A) |
| C | 0.11x(1+0.0001x)^-½ | 0.08x(1+0.0002x)^-½ | 0.22x(1+0.0004x)^-½ | 0.20x |
| D | 0.08x(1+0.0001x)^-½ | 0.06x(1+0.0015x)^-½ | 0.16x(1+0.0004x)^-½ | 0.14x(1+0.0003x)^-½ |
| E | 0.06x(1+0.0001x)^-½ | 0.03x(1+0.0003x)^-1 | 0.11x(1+0.0004x)^-½ | 0.08x(1+0.00015x)^-½ † |
| F | 0.04x(1+0.0001x)^-½ | 0.016x(1+0.0003x)^-1 | (as E) | (as E) † |

† The EPA ISC3 Vol. II (1999 draft) prints 0.0015 here instead of 0.00015. All other urban
entries agree. The original 1973 report could not be checked, so urban E/F results carry a
warning in the app, the API and the exports.

### Inhalation dose

$$
D_\mathrm{inh} = \left(\int_0^T C\,dt\right) B\, e_\mathrm{inh} = C_\mathrm{ss}\, T\, B\, e_\mathrm{inh}
$$

| Symbol | Quantity | Unit |
|---|---|---|
| C | activity concentration | Bq/m³ |
| Q | activity release rate at the source | Bq/s |
| u | wind speed (uniform) | m/s |
| x, y, z | downwind, crosswind (positive to the left of travel), height | m |
| H | release height | m |
| σy, σz | dispersion widths | m |
| T | exposure duration | s |
| C·T | time-integrated concentration | Bq·s/m³ |
| B | breathing rate | m³/s |
| e_inh | inhalation dose coefficient | Sv/Bq |
| D_inh | committed effective dose | Sv |

## Scientific data

Full register, with exact locators and verification status: [REFERENCES.md](REFERENCES.md).
All documents were read on 2026-10-28.

| Quantity | Value used | Source |
|---|---|---|
| I-131 half-life | 8.0233 (19) d | LNHB/DDEP table, p. 1 |
| Cs-137 half-life | 30.018 (22) a, with 1 a = 365.242198 d | LNHB/DDEP table, p. 1; BIPM Monographie-5 Vol. 4 introduction |
| Adult inhalation coefficients, I-131 | Type F 7.4E−09, M 2.4E−09, S 1.6E−09; vapours I₂ 2.0E−08, CH₃I 1.5E−08 Sv/Bq | ICRP Publication 119, Tables G.1 (p. 101) and H.1 (p. 122) |
| Adult inhalation coefficients, Cs-137 | Type F 4.6E−09, M 9.7E−09, S 3.9E−08 Sv/Bq | ICRP Publication 119, Table G.1 (p. 102) |
| Adult breathing rate | 22 m³/day (24-h average) = 2.546 × 10⁻⁴ m³/s | ICRP Publication 119, para. (5), p. 14 |
| σy, σz | Table above; valid 100 m < x < 10 km | Hanna et al. (1982), Table 4.5 |
| Minimum wind speed | 1.0 m/s (lower speeds are rejected) | EPA ISC3 Vol. II, p. 1-5 |

If a nuclide or chemical form has no verified coefficient, the code raises
`UnverifiedSourceError` and the app shows the reason. It never substitutes a value.

## Assumptions and choices

**Dose endpoint.** The dose is committed effective dose from inhalation (ICRP Publication 60
methodology) for an adult member of the public. The integration time is 50 years. This is the
dose committed by the activity inhaled during the exposure, and most of it is received *after*
the exposure ends. It is not combined with any other pathway.

**Default inhaled form.** The default is a particulate aerosol, AMAD 1 µm, absorption Type F,
for both nuclides. This is a design choice made by analogy with ICRP 119 Table E.1, which is
the *workplace* classification. ICRP's public defaults (Publications 71/72) could not be
accessed. Types M and S, and the iodine vapour forms, can be selected.

**Breathing rate.** The default is the ICRP reference adult value. The user can override it;
the override is labelled as a user value, not a validated constant.

**Time slider.** The slider sets the exposure duration T for a plume that is already at steady
state, so dose is proportional to T. Reading T as the release duration assumes the receptor is
exposed for the whole release; plume arrival, start-up and shutdown are not modelled. Receptors
whose travel time x/u exceeds T are flagged, because the steady-state assumption fails there.
Changing any input starts a fresh calculation, and nothing accumulates across weather changes.

**Wind direction.** The meteorological convention is used: the direction the wind blows
*from*, clockwise from north. The plume travels toward that direction + 180°. Map coordinates
are east/north in metres.

**Validity handling.** Each point carries a status:

| Status | Meaning | Value shown |
|---|---|---|
| ok | inside the supported range | the model value |
| upwind | x < 0 | the model's exact zero |
| source plane | x = 0 | unavailable: the formula is singular |
| near source | x < 100 m | unavailable: outside the sourced range |
| beyond range | x > 10 km | unavailable: outside the sourced range |

Unavailable values are `NaN` in Python, `null` in JSON, empty cells in CSV and gaps in charts,
never zero. Log-scale charts cannot draw zero; the captions say how many points are not drawn.

**Synthetic inputs.** The default release (10¹⁰ Bq/s, 50 m stack, 3 m/s westerly, class D) and
the receptors are illustrative choices, not a real facility or event.

## Architecture

```
src/plume_sandbox/   physics package (NumPy only): the single implementation of the equations
  data/              cited constants: nuclides.py, inhalation.py, dispersion.py
  plume.py, dispersion.py, decay.py, dose.py, geometry.py
  scenario.py        one Scenario -> receptors, profiles, grids (no state, no I/O)
validation/          independent reference values (math module only) and the report
app/                 FastAPI: request schemas, JSON views, CSV export, 3D field geometry
frontend/            HTML + ES modules, three.js and Plotly (vendored), no build step
tests/               pytest: core, provenance, references, API contract, 3D fields
notebooks/           executed validation notebook
scripts/             VALIDATION.md generator, screenshot/GIF capture
```

* **One physics implementation.** The browser draws only numbers the API returns. Contours
  (contourpy) and isosurfaces (scikit-image marching cubes) are computed in `app/fields.py`
  from model values on grids.
* **One shared scenario state.** Every chart, the table, the 3D view and the exports come from
  the same request. While a request is in flight the views are marked stale; responses to
  superseded requests are discarded.
* **Resolution.** The 2D profiles and receptors are point evaluations. The ground heatmap and
  dose contours use a 50 m grid (201 × 201) over the 10 km × 10 km domain. Isosurfaces use a
  120 × 41 × 61 plume-scaled volume grid, for display only. One update takes about 0.1–0.3 s on
  the server and about 0.65 s end to end in the browser on the development machine.
* **Colour scales.** The heatmap spans four decades below each scenario's maximum and rescales
  when inputs change; the legend shows the absolute values. Isosurfaces are drawn at 10 %, 1 %
  and 0.1 % of the peak concentration in the volume, with those values in the legend.
* **Exports.** CSV files (receptors, centreline, crosswind) start with `#` lines holding the full
  resolved scenario, units, source IDs and duration and dose assumptions. The 3D PNG export
  includes the legend, a scenario line and the disclaimer. The charts have their own PNG
  buttons.

![Full application view](docs/img/app.png)

The 3D PNG export, as produced by the app's own button:

![3D view export with legend](docs/img/scene3d.png)

## Validation summary

Details: [VALIDATION.md](VALIDATION.md). The test suite (`pytest`, 154 tests) runs offline.

* **Reference comparisons.** 51 values (half-lives in seconds, all σ table entries, plume
  concentrations including the reflection term, decay factors and doses) agree with
  independent `math`-only derivations to a relative error of 1 × 10⁻¹². Case PL-1 was also
  checked by manual arithmetic.
* **Sanity checks.**
  * With decay off, concentration halves when wind speed doubles.
  * A 50 m stack in class D gives a ground-level peak at x = 810 m, inside the sampled range.
  * Cs-137 loses 7.3 × 10⁻⁶ of its activity over the longest supported transit (10 km at
    1 m/s), well below the 10⁻⁴ tolerance chosen for "negligible".
  * The crosswind profile is symmetric.
* **Source cross-check.** The urban coefficients match ISC3 Vol. II except the documented E–F
  discrepancy.
* **Interface agreement.** API and CSV values are identical to the core. Isosurface vertices
  lie within 0.3–1.2 % (median) of their level. Dose contour vertices lie within 0.2–4.4 %
  (median) of their level, and are less accurate close to the source.

This is verification of the implementation against cited formulas. **No comparison with field
or tracer measurements has been made.**

## Limitations

* Steady state, uniform wind speed and direction, flat terrain. No buildings, terrain or
  obstacle effects in the physics; the 3D view draws flat ground only.
* Gaussian-plume results are supported only for 100 m ≤ x ≤ 10 km downwind, which is the range
  stated for the Briggs formulas. The 10 km × 10 km display does not make every point valid.
* An urban parameterisation (based on St. Louis data) is not evidence of validity for
  Singapore.
* Wind speeds below 1.0 m/s are rejected.
* There is no plume rise, deposition, washout, progeny transport, cloudshine, groundshine or
  ingestion.
* Dose coefficients are ICRP Publication 60-based (ICRP 119). ICRP Publication 158 (2024)
  updates them for iodine and caesium but was not accessible.
* The default absorption type for the public rests on a workplace analogy, as explained under
  "Default inhaled form".
* Urban E–F σz depends on which of two conflicting printed sources is right.
* Near the source, dose contour positions are approximate because the plume is narrower than
  the 50 m grid.
* Dose contour levels (0.01, 0.1, 1 mSv) are illustrative display levels, not safety
  boundaries.

## Future work

* Plume rise, with sourced formulas and validation.
* Cloudshine; dry and wet deposition with groundshine.
* ICRP Publication 158 coefficients, if they become accessible.
* A finite-release (puff) model for plume arrival and passage.
* Time-varying weather.

## Licence

Code: MIT ([LICENSE](LICENSE)). Vendored libraries keep their own MIT licences:
three.js 0.186.1 (`frontend/vendor/three/`) and plotly.js 4.1.2 (`frontend/vendor/plotly/`).
Scientific values are cited to their sources. ICRP states that it retains copyright on its
publications; only individual cited values are reproduced here. This is a note, not legal
advice.
