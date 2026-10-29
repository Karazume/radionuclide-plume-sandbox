// 3D sandbox. Draws only fields computed by the Python backend (ground grid, dose contours,
// isosurface meshes); nothing physical is calculated here.
//
// Map (east, north, height) in metres -> three.js world (x, y, z) = (east, height, -north).
// No vertical exaggeration. The ground is flat: the physics has no terrain or buildings.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { state, update } from "./state.js";
import { addReceptor, moveReceptor } from "./receptors.js";
import { compass, sci } from "./format.js";

export const HEATMAP_DECADES = 4;
export const ISO_COLOURS = ["#9ecae1", "#4292c6", "#08306b"]; // 0.1 %, 1 %, 10 % of peak
export const ISO_OPACITY = [0.18, 0.28, 0.55];
export const CONTOUR_COLOURS = { 0.01: "#2b8cbe", 0.1: "#e08214", 1: "#b2182b" };
// Viridis-like display palette (perceptually ordered); purely a colour mapping.
export const PALETTE = ["#440154", "#482878", "#3e4989", "#31688e", "#26828e", "#1f9e89",
                        "#35b779", "#6ece58", "#b5de2b", "#fde725"];

const world = (e, n, h = 0) => new THREE.Vector3(e, h, -n);
let renderer, scene, camera, controls, groundPlane, dynamic, markers, mode = "orbit";
let container, half;

export function decodeF32(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i += 1) bytes[i] = bin.charCodeAt(i);
  return new Float32Array(bytes.buffer);
}
function decodeU32(b64) { return new Uint32Array(decodeF32(b64).buffer); }

const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const PALETTE_RGB = PALETTE.map(hexRgb);

// sRGB colour (0-255) for t in [0, 1], interpolated in the same space as the CSS legend.
export function paletteColour(t) {
  const x = Math.min(1, Math.max(0, t)) * (PALETTE.length - 1);
  const i = Math.min(PALETTE.length - 2, Math.floor(x));
  const a = PALETTE_RGB[i], b = PALETTE_RGB[i + 1], f = x - i;
  return a.map((v, k) => Math.round(v + (b[k] - v) * f));
}

function label(text, size = 260, colour = "#1b2430") {
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  ctx.font = "600 48px system-ui, sans-serif";
  canvas.width = Math.ceil(ctx.measureText(text).width) + 24;
  canvas.height = 64;
  ctx.font = "600 48px system-ui, sans-serif";
  ctx.fillStyle = "rgba(255,255,255,0.85)";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = colour;
  ctx.textBaseline = "middle";
  ctx.fillText(text, 12, 34);
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({
    map: new THREE.CanvasTexture(canvas), depthTest: false, transparent: true }));
  sprite.scale.set((size * canvas.width) / canvas.height, size, 1);
  sprite.renderOrder = 10;
  return sprite;
}

function disposeGroup(group) {
  group.traverse((o) => {
    o.geometry?.dispose();
    if (o.material) {
      o.material.map?.dispose();
      o.material.dispose();
    }
  });
  group.clear();
}

export function initScene() {
  container = document.getElementById("scene");
  half = state.meta.domain_half_width_m;
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  container.prepend(renderer.domElement);

  scene = new THREE.Scene();
  scene.background = new THREE.Color("#eef1f5");
  camera = new THREE.PerspectiveCamera(40, 1, 10, 100_000);
  camera.position.set(-2500, 7500, 11000);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0, 0);
  controls.maxPolarAngle = Math.PI / 2 - 0.02;
  controls.addEventListener("change", render);

  scene.add(new THREE.AmbientLight(0xffffff, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 1.4);
  sun.position.set(-3000, 8000, 4000);
  scene.add(sun);

  // Flat ground, 1 km grid, north arrow and a 1 km scale bar.
  const base = new THREE.Mesh(new THREE.PlaneGeometry(2 * half, 2 * half),
                              new THREE.MeshBasicMaterial({ color: "#dde3ea" }));
  base.rotation.x = -Math.PI / 2;
  scene.add(base);
  groundPlane = base;
  const grid = new THREE.GridHelper(2 * half, 10, "#9aa5b4", "#b8c1cc");
  grid.position.y = 1.5;
  scene.add(grid);
  const north = label("N ↑", 320);
  north.position.copy(world(0, half + 600, 50));
  scene.add(north);
  const bar = new THREE.Line(new THREE.BufferGeometry().setFromPoints(
    [world(-half, -half - 300, 2), world(-half + 1000, -half - 300, 2)]),
    new THREE.LineBasicMaterial({ color: "#1b2430" }));
  scene.add(bar);
  const barLabel = label("1 km", 240);
  barLabel.position.copy(world(-half + 500, -half - 650, 2));
  scene.add(barLabel);

  dynamic = new THREE.Group();
  markers = new THREE.Group();
  scene.add(dynamic, markers);

  new ResizeObserver(resize).observe(container);
  resize();
  initInteraction();
}

function resize() {
  const w = container.clientWidth, h = container.clientHeight;
  renderer.setSize(w, h, false);
  renderer.domElement.style.width = "100%";
  renderer.domElement.style.height = "100%";
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  render();
}

export function render() { if (renderer) renderer.render(scene, camera); }

function heatmapTexture(g) {
  const [nx, ny] = [g.east_m[2], g.north_m[2]];
  const c = decodeF32(g.concentration_bq_m3);
  const data = new Uint8Array(nx * ny * 4);
  const top = g.max_concentration_bq_m3 > 0 ? Math.log10(g.max_concentration_bq_m3) : null;
  for (let k = 0; k < nx * ny; k += 1) {
    const v = c[k];
    let rgba = [0, 0, 0, 0]; // zero (upwind) or below the colour range: transparent
    if (Number.isNaN(v)) rgba = [120, 120, 120, 120]; // unavailable
    else if (v > 0 && top !== null) {
      const t = (Math.log10(v) - (top - HEATMAP_DECADES)) / HEATMAP_DECADES;
      if (t >= 0) rgba = [...paletteColour(t), 215];
    }
    data.set(rgba, 4 * k);
  }
  const tex = new THREE.DataTexture(data, nx, ny, THREE.RGBAFormat);
  tex.magFilter = THREE.NearestFilter;
  tex.minFilter = THREE.NearestFilter;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

const CONTOUR_WIDTH_M = 40;
const layers = { heatmap: new THREE.Group(), isosurfaces: new THREE.Group(),
                 contours: new THREE.Group() };

// Triangle strip of constant width along a polyline given as flat [east, north, ...] pairs.
function ribbon(xy, width, height) {
  const pos = [];
  const n = xy.length / 2;
  for (let i = 0; i < n - 1; i += 1) {
    const [e0, n0, e1, n1] = [xy[2 * i], xy[2 * i + 1], xy[2 * i + 2], xy[2 * i + 3]];
    const len = Math.hypot(e1 - e0, n1 - n0) || 1;
    const pe = (-(n1 - n0) / len) * (width / 2), pn = ((e1 - e0) / len) * (width / 2);
    const a = world(e0 + pe, n0 + pn, height), b = world(e0 - pe, n0 - pn, height);
    const c = world(e1 + pe, n1 + pn, height), d = world(e1 - pe, n1 - pn, height);
    for (const v of [a, b, c, b, d, c]) pos.push(v.x, v.y, v.z);
  }
  const geom = new THREE.BufferGeometry();
  geom.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  return geom;
}

function drawFields(f) {
  for (const group of Object.values(layers)) {
    disposeGroup(group);
    dynamic.add(group);
  }
  // Heatmap on a plane covering the grid cells (cell centres at the grid points).
  const g = f.ground;
  const dx = (g.east_m[1] - g.east_m[0]) / (g.east_m[2] - 1);
  const w = g.east_m[1] - g.east_m[0] + dx, h = g.north_m[1] - g.north_m[0] + dx;
  const heat = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({
    map: heatmapTexture(g), transparent: true, depthWrite: false }));
  heat.rotation.x = -Math.PI / 2;
  heat.position.copy(world((g.east_m[0] + g.east_m[1]) / 2, (g.north_m[0] + g.north_m[1]) / 2, 1));
  heat.renderOrder = 1;
  layers.heatmap.add(heat);

  // Dose contours (ground level), drawn as flat ribbons because WebGL lines are 1 px wide,
  // and last, so translucent isosurfaces never hide them.
  for (const c of f.dose_contours) {
    for (const line of c.lines) {
      const obj = new THREE.Mesh(ribbon(decodeF32(line), CONTOUR_WIDTH_M, 4),
        // transparent: true puts it in the sorted transparent pass, so renderOrder applies.
        new THREE.MeshBasicMaterial({ color: CONTOUR_COLOURS[c.level_msv], depthTest: false,
                                      transparent: true, side: THREE.DoubleSide }));
      obj.renderOrder = 20;
      layers.contours.add(obj);
    }
  }

  // Isosurfaces, outermost first so transparency sorts sensibly.
  f.isosurfaces.surfaces.slice().reverse().forEach((s, idx) => {
    if (!s.present) return;
    const i = ISO_COLOURS.length - 1 - idx;
    const v = decodeF32(s.vertices);
    const pos = new Float32Array(v.length);
    for (let k = 0; k < v.length; k += 3) {
      pos[k] = v[k]; pos[k + 1] = v[k + 2]; pos[k + 2] = -v[k + 1];
    }
    const geom = new THREE.BufferGeometry();
    geom.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geom.setIndex(new THREE.BufferAttribute(decodeU32(s.faces), 1));
    geom.computeVertexNormals();
    const mesh = new THREE.Mesh(geom, new THREE.MeshLambertMaterial({
      color: ISO_COLOURS[i], transparent: true, opacity: ISO_OPACITY[i],
      side: THREE.DoubleSide, depthWrite: false }));
    mesh.renderOrder = 5 + idx;
    layers.isosurfaces.add(mesh);
  });
}

export function setLayerVisible(name, visible) {
  layers[name].visible = visible;
  render();
}

function drawMarkers() {
  disposeGroup(markers);
  const s = state.scenario;
  const hStack = Math.max(s.release_height_m, 1);
  const stack = new THREE.Mesh(new THREE.CylinderGeometry(45, 45, hStack, 16),
                               new THREE.MeshLambertMaterial({ color: "#222831" }));
  stack.position.copy(world(s.source_east_m, s.source_north_m, hStack / 2));
  stack.userData = { kind: "source" };
  markers.add(stack);
  const top = new THREE.Mesh(new THREE.SphereGeometry(90, 16, 12),
                             new THREE.MeshLambertMaterial({ color: "#d62728" }));
  top.position.copy(world(s.source_east_m, s.source_north_m, hStack));
  top.userData = { kind: "source" };
  markers.add(top);
  const srcLabel = label(`Source, H = ${s.release_height_m} m`, 220);
  srcLabel.position.copy(world(s.source_east_m, s.source_north_m, hStack + 350));
  markers.add(srcLabel);

  for (const r of s.receptors) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(70, 16, 12),
                             new THREE.MeshLambertMaterial({ color: "#111111" }));
    m.position.copy(world(r.east_m, r.north_m, r.height_m + 70));
    m.userData = { kind: "receptor", id: r.id };
    markers.add(m);
    const l = label(r.id, 200);
    l.position.copy(world(r.east_m, r.north_m, r.height_m + 330));
    markers.add(l);
  }

  // Wind arrow in the north-west corner, pointing where the plume travels.
  const to = THREE.MathUtils.degToRad((s.wind_from_deg + 180) % 360);
  const dir = new THREE.Vector3(Math.sin(to), 0, -Math.cos(to));
  const origin = world(-half + 1200, half - 1200, 150).sub(dir.clone().multiplyScalar(700));
  markers.add(new THREE.ArrowHelper(dir, origin, 1400, 0x1f5fa8, 450, 300));
  const wl = label(`Wind from ${compass(s.wind_from_deg)}, ${s.wind_speed_m_s} m/s`, 220, "#1f5fa8");
  wl.position.copy(world(-half + 1200, half - 300, 200));
  markers.add(wl);
}

export function renderScene() {
  if (!renderer) return;
  const f = state.results?.fields;
  const resultsFor = state.results?.request_id;
  if (f && drawFields.last !== resultsFor) {
    drawFields(f);
    drawFields.last = resultsFor;
  }
  drawMarkers();
  const overlay = document.getElementById("scene-overlay");
  overlay.hidden = !state.stale && !state.error;
  overlay.textContent = state.error
    ? "Input not accepted: the 3D view still shows the previous inputs."
    : "Recalculating… fields shown are for the previous inputs.";
  renderLegend();
  render();
}

// --- Legend (HTML; the PNG export draws the same content) -----------------------------
export function legendModel() {
  const r = state.results;
  if (!r?.fields) return null;
  const g = r.fields.ground, iso = r.fields.isosurfaces;
  const max = g.max_concentration_bq_m3;
  return {
    heatTitle: `Ground-level concentration (z = ${g.height_m} m), Bq/m³`,
    heatTicks: max > 0
      ? Array.from({ length: HEATMAP_DECADES + 1 }, (_, k) => [1 - k / HEATMAP_DECADES, sci(max / 10 ** k, 2)])
      : [],
    heatNote: `Colour scale spans ${HEATMAP_DECADES} decades below this scenario's maximum and ` +
      "rescales when inputs change. Transparent: zero (upwind) or below range. Grey: unavailable " +
      "(x < 100 m downwind, source plane, or > 10 km).",
    iso: iso.surfaces.map((s, i) => ({
      colour: ISO_COLOURS[ISO_COLOURS.length - 1 - i], opacity: ISO_OPACITY[ISO_COLOURS.length - 1 - i],
      text: `${100 * s.fraction_of_peak}% of volume peak = ${sci(s.level_bq_m3, 2)} Bq/m³` +
        (s.present ? "" : " (not present)"),
    })),
    contourTitle: `Dose contours, inhalation, z = ${g.height_m} m, T = ${Math.round(r.assumptions.exposure_duration_s)} s, ` +
      "adult (illustrative levels, not safety boundaries)",
    contours: r.fields.dose_contours.map((c) => ({
      colour: CONTOUR_COLOURS[c.level_msv],
      text: `${c.level_msv} mSv${c.reached ? "" : " — not reached"}`,
    })),
    isoNote: "Isosurfaces cover the full supported range (100 m to 10 km downwind) and may " +
      "extend past the ground grid. Levels rescale with each scenario's peak.",
    terrain: "Flat terrain; no buildings or obstacles in the physics. Grid: 1 km. No vertical exaggeration.",
  };
}

function renderLegend() {
  const el = document.getElementById("scene-legend");
  const m = legendModel();
  if (!m) { el.replaceChildren(); return; }
  const gradient = `linear-gradient(to top, ${PALETTE.join(", ")})`;
  el.innerHTML = `
    <div class="lg-title">${m.heatTitle}</div>
    <div class="lg-bar"><span class="lg-grad" style="background:${gradient}"></span>
      <span class="lg-ticks">${m.heatTicks.map(([t, txt]) =>
        `<span style="bottom:${t * 100}%">${txt}</span>`).join("")}</span></div>
    <div class="lg-note">${m.heatNote}</div>
    <div class="lg-title">Isosurfaces (3D concentration)</div>
    ${m.iso.map((i) => `<div class="lg-row"><span class="sw" style="background:${i.colour}"></span>${i.text}</div>`).join("")}
    <div class="lg-note">${m.isoNote}</div>
    <div class="lg-title">${m.contourTitle}</div>
    ${m.contours.map((c) => `<div class="lg-row"><span class="ln" style="background:${c.colour}"></span>${c.text}</div>`).join("")}
    <div class="lg-note">${m.terrain}</div>`;
}

// --- Interaction: place source, add receptors, drag markers ---------------------------
function groundPoint(event) {
  const rect = renderer.domElement.getBoundingClientRect();
  const ndc = new THREE.Vector2(((event.clientX - rect.left) / rect.width) * 2 - 1,
                                -((event.clientY - rect.top) / rect.height) * 2 + 1);
  const ray = new THREE.Raycaster();
  ray.setFromCamera(ndc, camera);
  return { ray, hit: ray.intersectObject(groundPlane)[0] };
}

const clampDomain = (v) => Math.round(Math.max(-half, Math.min(half, v)));

function initInteraction() {
  const canvas = renderer.domElement;
  let dragging = null, moved = false, downAt = null;
  for (const btn of document.querySelectorAll("[data-mode]")) {
    btn.addEventListener("click", () => {
      mode = btn.dataset.mode;
      for (const b of document.querySelectorAll("[data-mode]")) {
        b.setAttribute("aria-pressed", String(b === btn));
      }
    });
  }
  canvas.addEventListener("pointerdown", (event) => {
    downAt = [event.clientX, event.clientY];
    const { ray } = groundPoint(event);
    const hit = ray.intersectObjects(markers.children.filter((o) => o.userData.kind))[0];
    if (hit) {
      dragging = hit.object.userData;
      moved = false;
      controls.enabled = false;
      canvas.setPointerCapture(event.pointerId);
    }
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!dragging) return;
    const { hit } = groundPoint(event);
    if (!hit) return;
    moved = true;
    const e = clampDomain(hit.point.x), n = clampDomain(-hit.point.z);
    for (const o of markers.children) {
      const same = o.userData.kind === dragging.kind && o.userData.id === dragging.id;
      if (same) { o.position.x = e; o.position.z = -n; }
    }
    render();
  });
  canvas.addEventListener("pointerup", (event) => {
    if (dragging) {
      const { hit } = groundPoint(event);
      if (moved && hit) {
        const e = clampDomain(hit.point.x), n = clampDomain(-hit.point.z);
        if (dragging.kind === "source") update({ source_east_m: e, source_north_m: n });
        else moveReceptor(dragging.id, e, n);
      }
      dragging = null;
      controls.enabled = true;
      return;
    }
    const isClick = downAt && Math.hypot(event.clientX - downAt[0], event.clientY - downAt[1]) < 5;
    if (mode === "orbit" || !isClick) return; // a drag rotates the view; only clicks place
    const { hit } = groundPoint(event);
    if (!hit) return;
    const e = clampDomain(hit.point.x), n = clampDomain(-hit.point.z);
    if (mode === "source") update({ source_east_m: e, source_north_m: n });
    if (mode === "receptor") addReceptor(e, n, 0);
  });
}

export function sceneCanvas() { render(); return renderer.domElement; }
