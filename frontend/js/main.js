import { downloadCsv, getMeta } from "./api.js";
import { initControls, renderControls } from "./controls.js";
import { renderCharts } from "./charts.js";
import { renderPanels, renderStatus } from "./panels.js";
import { addReceptor, renderReceptors } from "./receptors.js";
import { requestBody, state, subscribe, update } from "./state.js";

// Starting receptors (synthetic): 1 km and 3 km downwind of the default source, one off-axis.
const START_RECEPTORS = [
  { id: "R1", east_m: -2000, north_m: 0, height_m: 0 },
  { id: "R2", east_m: 0, north_m: 0, height_m: 0 },
  { id: "R3", east_m: 0, north_m: 400, height_m: 1.5 },
];

async function main() {
  state.meta = await getMeta();
  state.scenario = { ...state.meta.defaults, receptors: START_RECEPTORS };
  initControls();
  subscribe(renderStatus);
  subscribe(renderControls);
  subscribe(renderPanels);
  subscribe(renderCharts);
  subscribe(renderReceptors);

  document.getElementById("add-receptor").addEventListener("click", () => addReceptor());
  for (const btn of document.querySelectorAll("[data-export]")) {
    btn.addEventListener("click", async () => {
      if (state.stale) return alert("Wait for the results to update before exporting.");
      try { await downloadCsv(btn.dataset.export, requestBody()); } catch (e) { alert(e.message); }
    });
  }
  update();
}

main().catch((err) => {
  document.getElementById("statusbar").textContent = `Failed to start: ${err.message}`;
});
