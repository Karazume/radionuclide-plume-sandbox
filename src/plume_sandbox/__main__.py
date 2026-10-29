"""Print concentration and inhalation dose for the default synthetic scenario.

Run with:  python -m plume_sandbox
"""

from .scenario import Receptor, Scenario, assumptions, receptor_rows, warnings


def main() -> None:
    # Receptors on the plume centreline (the default wind blows from the west, so the plume
    # travels east from the source at east = -3000 m). Synthetic inputs, for illustration.
    s = Scenario(receptors=(
        Receptor("R50", -2950.0, 0.0),
        Receptor("R500", -2500.0, 0.0),
        Receptor("R1k", -2000.0, 0.0),
        Receptor("R2k", -1000.0, 0.0),
        Receptor("R5k", 2000.0, 0.0),
        Receptor("Upwind", -4000.0, 0.0),
    ))
    print("Radionuclide Plume Sandbox - synthetic example")
    print("Educational demonstration; not a regulatory-grade assessment or "
          "emergency-planning tool.\n")
    a = assumptions(s)
    for key in ("nuclide", "release_rate_bq_s", "release_height_m", "wind_speed_m_s",
                "wind_from_deg", "stability_class", "setting", "exposure_duration_s",
                "inhalation_form_description", "dose_coefficient_sv_per_bq",
                "breathing_rate_m3_s", "dose_endpoint"):
        print(f"  {key}: {a[key]}")
    print()
    print(f"{'receptor':>8} {'x down (m)':>11} {'C (Bq/m3)':>12} {'dose (mSv)':>12}  status")
    for row in receptor_rows(s):
        print(f"{row['id']:>8} {row['downwind_distance_m']:>11.0f} "
              f"{row['concentration_bq_m3']:>12.4g} {row['dose_sv'] * 1e3:>12.4g}  "
              f"{row['status_text']}")
    for w in warnings(s):
        print(f"WARNING: {w}")


if __name__ == "__main__":
    main()
