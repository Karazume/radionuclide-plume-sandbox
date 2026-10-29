// Linked 2D charts drawn from the latest results. Plotly only displays numbers from the API.
import { state } from "./state.js";
import { sci } from "./format.js";

const FONT = { family: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif", size: 12 };
const CONFIG = { responsive: true, displaylogo: false,
                 toImageButtonOptions: { format: "png", scale: 2 } };
const BLUE = "#1f5fa8", ORANGE = "#c46a12", GREY = "#8a94a3";

function base(title, xTitle, yTitle, yType = "linear") {
  return {
    title: { text: title, font: { ...FONT, size: 13 }, x: 0.02 },
    font: FONT, margin: { l: 70, r: 15, t: 40, b: 50 }, showlegend: true,
    legend: { orientation: "h", y: -0.25, font: { size: 11 } },
    xaxis: { title: { text: xTitle }, zeroline: false },
    yaxis: { title: { text: yTitle }, type: yType, exponentformat: "power" },
    shapes: [], annotations: [],
  };
}

// Log axes cannot show zero or unavailable values: pass null (a gap) and say so.
function forLog(values) {
  let hidden = 0;
  const out = values.map((v) => {
    if (v === null || v <= 0) { hidden += 1; return null; }
    return v;
  });
  return { out, hidden };
}

// Display range for a log axis: from DECADES below the largest value to just above it.
// Smaller (positive) values are still in the data but fall below the plotted range.
const DECADES = 6;
function logRange(...series) {
  const max = Math.max(...series.flat().filter((v) => v !== null && v > 0));
  return Number.isFinite(max) ? [Math.log10(max) - DECADES, Math.log10(max) + 0.3] : undefined;
}

function unavailableBand(layout, xMax) {
  layout.shapes.push({ type: "rect", xref: "x", yref: "paper", x0: 0, x1: xMax, y0: 0, y1: 1,
                       fillcolor: "#d05454", opacity: 0.08, line: { width: 0 } });
  layout.annotations.push({ xref: "x", yref: "paper", x: xMax, y: 0.98, xanchor: "left",
                            text: " < 100 m: unavailable", showarrow: false,
                            font: { size: 10, color: "#a03c3c" } });
}

function emptyNote(layout, text) {
  layout.annotations.push({ xref: "paper", yref: "paper", x: 0.5, y: 0.5, showarrow: false,
                            text, font: { size: 12, color: "#5b6675" } });
}

export function renderCharts() {
  const r = state.results;
  if (!r) return;
  const cl = r.centreline, cw = r.crosswind, a = r.assumptions;
  const minX = state.meta.limits.min_distance_m;
  const xKm = cl.x_m;

  // 1. Centreline concentration.
  const c = forLog(cl.concentration_bq_m3);
  const l1 = base(`Centreline concentration at z = ${cl.height_m} m`, "Downwind distance x (m)",
                  "C (Bq/m³)", "log");
  unavailableBand(l1, minX);
  l1.shapes.push({ type: "line", xref: "x", yref: "paper", x0: cw.x_m, x1: cw.x_m, y0: 0, y1: 1,
                   line: { color: GREY, dash: "dot", width: 1 } });
  if (c.out.every((v) => v === null)) emptyNote(l1, "No positive values to show on a log axis");
  l1.yaxis.range = logRange(c.out);
  Plotly.react("chart-conc", [{
    x: xKm, y: c.out, mode: "lines", name: "C on centreline (y = 0)", line: { color: BLUE },
    hovertemplate: "x = %{x} m<br>C = %{y:.3e} Bq/m³<extra></extra>",
  }], l1, CONFIG);
  document.getElementById("cap-conc").textContent =
    `Sampling height ${cl.height_m} m. ${c.hidden} of ${xKm.length} points not drawn ` +
    "(unavailable outside 100 m–10 km, or zero). Axis spans 6 decades below the maximum; " +
    "smaller values lie below it. Dotted line: crosswind profile distance.";

  // 2. Dose vs distance (log axis, mSv), with illustrative levels and receptors.
  const doseMsv = cl.dose_sv.map((v) => (v === null ? null : v * 1e3));
  const d = forLog(doseMsv);
  const l2 = base(`Inhalation dose, T = ${Math.round(a.exposure_duration_s)} s, z = ${cl.height_m} m`,
                  "Downwind distance x (m)", "Committed effective dose (mSv)", "log");
  unavailableBand(l2, minX);
  for (const level of state.meta.illustrative_dose_levels_msv) {
    l2.shapes.push({ type: "line", xref: "paper", yref: "y", x0: 0, x1: 1, y0: level, y1: level,
                     line: { color: GREY, dash: "dash", width: 1 } });
    l2.annotations.push({ xref: "paper", yref: "y", x: 1, y: Math.log10(level), xanchor: "right",
                          yanchor: "bottom", showarrow: false, font: { size: 10, color: GREY },
                          text: `${level} mSv (illustrative)` });
  }
  const traces = [{
    x: xKm, y: d.out, mode: "lines", name: "Centreline dose", line: { color: ORANGE },
    hovertemplate: "x = %{x} m<br>dose = %{y:.3e} mSv<extra></extra>",
  }];
  const rec = r.receptors.filter((p) => p.dose_sv !== null && p.dose_sv > 0);
  if (rec.length) {
    traces.push({
      x: rec.map((p) => p.downwind_distance_m), y: rec.map((p) => p.dose_sv * 1e3),
      text: rec.map((p) => p.id), mode: "markers+text", textposition: "top center",
      name: "Receptors (at their own y, z)", marker: { color: "#222", size: 7, symbol: "diamond" },
      hovertemplate: "%{text}: x = %{x:.0f} m<br>dose = %{y:.3e} mSv<extra></extra>",
    });
  }
  if (d.out.every((v) => v === null)) emptyNote(l2, "No positive values to show on a log axis");
  l2.yaxis.range = logRange(d.out, traces[1] ? traces[1].y : []);
  Plotly.react("chart-dose", traces, l2, CONFIG);
  document.getElementById("cap-dose").textContent =
    "Axis spans 6 decades below the maximum. " +
    `Pathway: inhalation only. ${a.inhalation_form_description}; e = ${sci(a.dose_coefficient_sv_per_bq, 2)} ` +
    `Sv/Bq; breathing rate ${sci(a.breathing_rate_m3_s, 3)} m³/s. Committed dose from intake ` +
    "during T, mostly received later. Off-axis receptors lie below the centreline curve.";

  // 3. Crosswind profile.
  const l3 = base(`Crosswind profile at x = ${cw.x_m} m, z = ${cw.height_m} m`,
                  "Crosswind distance y (m, + = left of travel)", "C (Bq/m³)");
  const allNull = cw.concentration_bq_m3.every((v) => v === null);
  if (allNull) {
    const code = cw.status[0];
    emptyNote(l3, `Unavailable: ${state.meta.status_text[code]}`);
  }
  Plotly.react("chart-cross", [{
    x: cw.y_m, y: cw.concentration_bq_m3, mode: "lines", name: "C across the plume",
    line: { color: BLUE }, hovertemplate: "y = %{x:.0f} m<br>C = %{y:.3e} Bq/m³<extra></extra>",
  }], l3, CONFIG);
  document.getElementById("cap-cross").textContent =
    "Same scenario as the other charts. Linear axis; y range is ±5 σy at this distance " +
    "(clipped to 200 m–5 km; ±1 km where σy is unavailable).";
}
