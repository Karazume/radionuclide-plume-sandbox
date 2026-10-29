import { downloadCsv, getMeta } from "./api.js";
import { initControls, renderControls } from "./controls.js";
import { renderCharts } from "./charts.js";
import { downloadPng } from "./export_png.js";
import { renderPanels, renderStatus } from "./panels.js";
import { addReceptor, renderReceptors } from "./receptors.js";
import { initScene, renderScene, setLayerVisible } from "./scene3d.js";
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
  state.views.include_fields = true;
  initControls();
  initScene();
  subscribe(renderStatus);
  subscribe(renderControls);
  subscribe(renderPanels);
  subscribe(renderCharts);
  subscribe(renderReceptors);
  subscribe(renderScene);

  document.getElementById("add-receptor").addEventListener("click", () => addReceptor());
  for (const btn of document.querySelectorAll("[data-export]")) {
    btn.addEventListener("click", async () => {
      if (state.stale) return alert("Wait for the results to update before exporting.");
      try { await downloadCsv(btn.dataset.export, requestBody()); } catch (e) { alert(e.message); }
    });
  }
  for (const box of document.querySelectorAll("[data-layer]")) {
    box.addEventListener("change", () => setLayerVisible(box.dataset.layer, box.checked));
  }
  document.getElementById("export-png").addEventListener("click", () => {
    if (state.stale) return alert("Wait for the results to update before exporting.");
    downloadPng();
  });
  update();
}

main().catch((err) => {
  document.getElementById("statusbar").textContent = `Failed to start: ${err.message}`;
});
