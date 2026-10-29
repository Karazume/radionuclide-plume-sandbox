// Scenario controls. Inputs edit `state.scenario` / `state.views`; nothing is computed here.
import { state, update } from "./state.js";
import { compass, duration, sci, secondsToSlider, sliderToSeconds } from "./format.js";

const $ = (sel) => document.querySelector(sel);

function fillSelect(el, options) {
  el.replaceChildren(...options.map(([value, label]) => new Option(label, value)));
}

function formsFor(nuclide) {
  return state.meta.nuclides[nuclide].forms;
}

function parse(el) {
  if (el.dataset.type === "bool") return el.checked;
  if (el.dataset.type === "number") {
    const v = Number(el.value.trim());
    return el.value.trim() !== "" && Number.isFinite(v) ? v : null;
  }
  return el.value;
}

function onEdit(el) {
  const value = parse(el);
  if (el.dataset.type === "number" && value === null) {
    el.classList.add("invalid");
    return;
  }
  el.classList.remove("invalid");
  if (el.dataset.field) {
    const patch = { [el.dataset.field]: value };
    if (el.dataset.field === "nuclide") patch.form = state.meta.nuclides[value].default_form;
    update(patch);
  } else if (el.dataset.view) {
    update({}, { [el.dataset.view]: value });
  }
}

export function initControls() {
  const m = state.meta;
  fillSelect($("#nuclide"), Object.keys(m.nuclides).map((n) => [n, n]));
  fillSelect($("#stability"), m.stability_classes.map((c) => [c, c]));
  fillSelect($("#setting"), m.settings.map((s) => [s, s]));

  for (const el of document.querySelectorAll("[data-field], [data-view]")) {
    el.addEventListener(el.tagName === "SELECT" || el.type === "checkbox" ? "change" : "input",
      () => onEdit(el));
  }

  const slider = $("#duration");
  slider.addEventListener("input", () =>
    update({ exposure_duration_s: Math.round(sliderToSeconds(Number(slider.value))) }));

  const useDefault = $("#breathing-default");
  const rate = $("#breathing-rate");
  useDefault.addEventListener("change", () => {
    rate.disabled = useDefault.checked;
    update({ breathing_rate_m3_s: useDefault.checked ? null : Number(rate.value) });
  });
  rate.addEventListener("input", () => {
    const v = parse(rate);
    rate.classList.toggle("invalid", v === null);
    if (v !== null) update({ breathing_rate_m3_s: v });
  });
  rate.value = (22 / 86400).toPrecision(4);
}

// Reflect the current state in the controls (called on every state change).
export function renderControls() {
  const s = state.scenario;
  const forms = formsFor(s.nuclide);
  const formSel = $("#form");
  if (formSel.options.length !== forms.length || formSel.dataset.nuclide !== s.nuclide) {
    fillSelect(formSel, forms.map((f) => [f.form, `${f.form}: ${f.description}`]));
    formSel.dataset.nuclide = s.nuclide;
  }
  for (const el of document.querySelectorAll("[data-field], [data-view]")) {
    if (document.activeElement === el && el.type !== "range") continue; // don't fight typing
    const v = el.dataset.field ? s[el.dataset.field] : state.views[el.dataset.view];
    if (el.dataset.type === "bool") el.checked = Boolean(v);
    else if (el.dataset.field === "form") el.value = v ?? state.meta.nuclides[s.nuclide].default_form;
    else if (v !== null && v !== undefined && !el.classList.contains("invalid")) {
      el.value = typeof v === "number" && Math.abs(v) >= 1e5 ? v.toExponential() : v;
    }
  }
  const form = forms.find((f) => f.form === (s.form ?? state.meta.nuclides[s.nuclide].default_form));
  $("#coefficient-hint").textContent =
    `e = ${sci(form.value_sv_per_bq, 2)} Sv/Bq, adult member of the public (${form.source}).`;

  const to = (s.wind_from_deg + 180) % 360;
  $("#wind-hint").textContent =
    `Wind from ${compass(s.wind_from_deg)} (${s.wind_from_deg}°): plume travels toward ` +
    `${compass(to)} (${to}°). Minimum supported speed ${state.meta.limits.min_wind_speed_m_s} m/s.`;

  const slider = $("#duration");
  if (document.activeElement !== slider) slider.value = secondsToSlider(s.exposure_duration_s);
  $("#duration-out").textContent = duration(s.exposure_duration_s);
  $("#crosswind-out").textContent = `${state.views.crosswind_x_m} m`;

  const b = s.breathing_rate_m3_s;
  $("#breathing-default").checked = b === null;
  $("#breathing-rate").disabled = b === null;
  const shown = b === null ? 22 / 86400 : b;
  $("#breathing-hint").textContent = b === null
    ? `${sci(shown, 4)} m³/s = 22 m³/day (ICRP 119, para. 5, p. 14; 24-h average adult).`
    : `User value: ${sci(shown * 86400, 3)} m³/day. Not a validated physiological constant.`;
}
