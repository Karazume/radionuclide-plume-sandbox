// Status bar, warnings and the assumptions list.
import { state } from "./state.js";

const LABELS = {
  release_rate_bq_s: "Release rate (Bq/s)",
  release_height_m: "Release height (m)",
  plume_rise: "Plume rise",
  wind_speed_m_s: "Wind speed (m/s)",
  wind_convention: "Wind direction convention",
  plume_travel_toward_deg: "Plume travels toward (°)",
  sigma_source_row: "Dispersion row used",
  sigma_source: "Dispersion source",
  half_life: "Half-life",
  half_life_source: "Half-life source",
  transit_decay: "Transit decay",
  progeny: "Progeny",
  exposure_duration_s: "Exposure duration (s)",
  duration_interpretation: "Duration meaning",
  dose_endpoint: "Dose endpoint",
  inhalation_form_description: "Inhaled form",
  dose_coefficient_sv_per_bq: "Dose coefficient (Sv/Bq)",
  dose_coefficient_source: "Coefficient source",
  breathing_rate_m3_s: "Breathing rate (m³/s)",
  breathing_rate_source: "Breathing rate source",
  terrain: "Terrain",
  wind_field: "Wind field",
};

export function renderStatus() {
  const bar = document.getElementById("statusbar");
  bar.classList.toggle("stale", state.stale && !state.error);
  bar.classList.toggle("error", Boolean(state.error));
  if (state.error) {
    bar.textContent = `Input not accepted: ${state.error}. Results below are for the previous inputs.`;
  } else if (state.stale) {
    bar.textContent = "Recalculating… results below are for the previous inputs.";
  } else {
    const r = state.results;
    bar.textContent = `Up to date (request ${r.request_id}). All views show ${r.scenario.nuclide}, ` +
      `stability ${r.scenario.stability} ${r.scenario.setting}, u = ${r.scenario.wind_speed_m_s} m/s.`;
  }
  for (const el of document.querySelectorAll(".charts, #receptor-table")) {
    el.classList.add("results");
    el.classList.toggle("is-stale", state.stale);
  }
}

export function renderPanels() {
  const r = state.results;
  if (!r) return;
  const w = document.getElementById("warnings");
  w.replaceChildren(...r.warnings.map((text) =>
    Object.assign(document.createElement("div"), { className: "warning", textContent: text })));
  const dl = document.getElementById("assumptions");
  dl.replaceChildren();
  for (const [key, label] of Object.entries(LABELS)) {
    if (!(key in r.assumptions)) continue;
    dl.append(Object.assign(document.createElement("dt"), { textContent: label }),
              Object.assign(document.createElement("dd"), { textContent: String(r.assumptions[key]) }));
  }
}
