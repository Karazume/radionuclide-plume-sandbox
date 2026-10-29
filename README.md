# Radionuclide Plume Sandbox

Educational steady-state Gaussian-plume model for radionuclide dispersion, transit decay and
inhalation dose, with every scientific constant traced to a cited source.

**Educational demonstration; not a regulatory-grade assessment or emergency-planning tool.**

Independent portfolio project. It is not endorsed, commissioned or validated by NUS, SNRSI or
any other organisation.

Status: phase 1 (physics core). Full documentation follows in phase 4.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-lock.txt   # Windows; use .venv/bin/python elsewhere
.venv/Scripts/python -m pip install -e . --no-deps
.venv/Scripts/python -m plume_sandbox      # synthetic example: concentration and dose
.venv/Scripts/python -m pytest             # tests
```

See [REFERENCES.md](REFERENCES.md) for sources and [VALIDATION.md](VALIDATION.md) for checks.
