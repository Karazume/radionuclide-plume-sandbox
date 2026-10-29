// Receptor table: edit inputs in state.scenario.receptors; computed columns come from results.
import { state, update } from "./state.js";
import { metres, sci } from "./format.js";

const tbody = () => document.querySelector("#receptor-table tbody");

function setReceptors(list) { update({ receptors: list }); }

function nextId() {
  const used = new Set(state.scenario.receptors.map((r) => r.id));
  let n = state.scenario.receptors.length + 1;
  while (used.has(`R${n}`)) n += 1;
  return `R${n}`;
}

export function addReceptor(east_m = 0, north_m = 0, height_m = 0) {
  setReceptors([...state.scenario.receptors, { id: nextId(), east_m, north_m, height_m }]);
}

export function moveReceptor(id, east_m, north_m) {
  setReceptors(state.scenario.receptors.map((r) => (r.id === id ? { ...r, east_m, north_m } : r)));
}

function cell(text, cls = "") {
  const td = document.createElement("td");
  td.textContent = text;
  if (cls) td.className = cls;
  return td;
}

function inputCell(value, onChange, cls = "") {
  const td = document.createElement("td");
  const inp = Object.assign(document.createElement("input"), { value, className: cls });
  inp.addEventListener("change", () => onChange(inp));
  td.append(inp);
  return td;
}

let listening = false;

export function renderReceptors() {
  const rows = new Map((state.results?.receptors ?? []).map((r) => [r.id, r]));
  const body = tbody();
  if (!listening) {
    // Rendering is skipped while an input has focus (so typing is not lost); catch up on blur.
    body.addEventListener("focusout", () => setTimeout(renderReceptors, 0));
    listening = true;
  }
  if (body.contains(document.activeElement)) return;
  body.replaceChildren();
  state.scenario.receptors.forEach((rec, i) => {
    const tr = document.createElement("tr");
    const edit = (key, parseNum = true) => (inp) => {
      const v = parseNum ? Number(inp.value) : inp.value.trim();
      if ((parseNum && !Number.isFinite(v)) || v === "") { inp.classList.add("invalid"); return; }
      setReceptors(state.scenario.receptors.map((r, j) => (j === i ? { ...r, [key]: v } : r)));
    };
    tr.append(
      inputCell(rec.id, edit("id", false), "id"),
      inputCell(rec.east_m, edit("east_m")),
      inputCell(rec.north_m, edit("north_m")),
      inputCell(rec.height_m, edit("height_m")),
    );
    const res = rows.get(rec.id);
    if (res) {
      const unavailable = res.concentration_bq_m3 === null;
      tr.append(
        cell(metres(res.downwind_distance_m)),
        cell(metres(res.crosswind_distance_m)),
        cell(metres(res.horizontal_distance_m)),
        cell(sci(res.concentration_bq_m3), unavailable ? "unavailable" : ""),
        cell(res.dose_sv === null ? "unavailable" : sci(res.dose_sv * 1e3), unavailable ? "unavailable" : ""),
        cell(res.pathway, "text"),
        cell(res.status === "OK"
          ? (res.steady_state_reached ? "ok" : "ok; travel time > T")
          : res.status_text, "text"),
      );
    } else {
      for (let k = 0; k < 7; k += 1) tr.append(cell("…"));
    }
    const del = document.createElement("button");
    del.type = "button";
    del.textContent = "Remove";
    del.addEventListener("click", () =>
      setReceptors(state.scenario.receptors.filter((_, j) => j !== i)));
    const tdDel = document.createElement("td");
    tdDel.append(del);
    tr.append(tdDel);
    body.append(tr);
  });
  const note = document.querySelector("#receptor-note");
  const h = [...new Set(state.scenario.receptors.map((r) => r.height_m))];
  note.textContent = state.scenario.receptors.length
    ? `Sampling heights: ${h.join(", ")} m above ground. Downwind x is measured along the plume ` +
      "travel direction; horizontal distance is the straight-line distance from the source. " +
      "Dose: committed effective dose (inhalation) for exposure duration T. " +
      "\"travel time > T\": the plume would not reach this point within T, so the steady-state " +
      "assumption does not hold there."
    : "No receptors. Add one to read concentration and dose at a point.";
}
