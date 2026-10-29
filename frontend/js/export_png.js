// PNG export of the 3D view with its legend, scenario summary and disclaimer drawn in.
import { state } from "./state.js";
import { legendModel, PALETTE, sceneCanvas } from "./scene3d.js";

const FONT = "system-ui, -apple-system, Segoe UI, Roboto, sans-serif";

function wrap(ctx, text, maxWidth) {
  const words = text.split(" ");
  const lines = [];
  let line = "";
  for (const w of words) {
    const test = line ? `${line} ${w}` : w;
    if (ctx.measureText(test).width > maxWidth && line) { lines.push(line); line = w; }
    else line = test;
  }
  if (line) lines.push(line);
  return lines;
}

export function composePng() {
  const view = sceneCanvas();
  const m = legendModel();
  const a = state.results.assumptions;
  const legendW = 420, pad = 16, headerH = 64, footerH = 40;
  const out = document.createElement("canvas");
  out.width = view.width + legendW;
  out.height = Math.max(view.height, 560) + headerH + footerH;
  const ctx = out.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, out.width, out.height);
  ctx.drawImage(view, 0, headerH);

  ctx.fillStyle = "#1b2430";
  ctx.font = `700 22px ${FONT}`;
  ctx.fillText("Radionuclide Plume Sandbox — 3D view", pad, 28);
  ctx.font = `13px ${FONT}`;
  ctx.fillText(`${a.nuclide}, Q = ${a.release_rate_bq_s.toExponential(2)} Bq/s, H = ${a.release_height_m} m, ` +
    `u = ${a.wind_speed_m_s} m/s from ${a.wind_from_deg}°, class ${a.stability_class} ${a.setting}, ` +
    `T = ${Math.round(a.exposure_duration_s)} s, ${a.inhalation_form_description}`, pad, 50);

  // Legend column.
  let x = view.width + pad, y = headerH + 8;
  const width = legendW - 2 * pad;
  const title = (t) => {
    ctx.font = `600 13px ${FONT}`;
    ctx.fillStyle = "#1b2430";
    for (const l of wrap(ctx, t, width)) { y += 17; ctx.fillText(l, x, y); }
    y += 6;
  };
  const note = (t) => {
    ctx.font = `11px ${FONT}`;
    ctx.fillStyle = "#5b6675";
    for (const l of wrap(ctx, t, width)) { y += 14; ctx.fillText(l, x, y); }
    y += 8;
  };
  title(m.heatTitle);
  const barH = 160;
  const grad = ctx.createLinearGradient(0, y + barH, 0, y);
  PALETTE.forEach((c, i) => grad.addColorStop(i / (PALETTE.length - 1), c));
  ctx.fillStyle = grad;
  ctx.fillRect(x, y, 22, barH);
  ctx.font = `11px ${FONT}`;
  ctx.fillStyle = "#1b2430";
  for (const [t, txt] of m.heatTicks) ctx.fillText(txt, x + 30, y + (1 - t) * barH + 4);
  y += barH + 4;
  note(m.heatNote);
  title("Isosurfaces (3D concentration)");
  for (const i of m.iso) {
    ctx.fillStyle = i.colour;
    ctx.fillRect(x, y + 2, 16, 12);
    ctx.fillStyle = "#1b2430";
    ctx.font = `12px ${FONT}`;
    ctx.fillText(i.text, x + 24, y + 12);
    y += 18;
  }
  note(m.isoNote);
  title(m.contourTitle);
  for (const c of m.contours) {
    ctx.fillStyle = c.colour;
    ctx.fillRect(x, y + 6, 22, 3);
    ctx.fillStyle = "#1b2430";
    ctx.font = `12px ${FONT}`;
    ctx.fillText(c.text, x + 30, y + 12);
    y += 18;
  }
  y += 6;
  note(m.terrain);
  for (const w of state.results.warnings) note(`Warning: ${w}`);

  ctx.font = `600 12px ${FONT}`;
  ctx.fillStyle = "#8a5a00";
  ctx.fillText("Educational demonstration; not a regulatory-grade assessment or emergency-planning tool.",
               pad, out.height - 16);
  return out;
}

export function downloadPng() {
  const canvas = composePng();
  const a = Object.assign(document.createElement("a"), {
    href: canvas.toDataURL("image/png"), download: "plume_3d_view.png" });
  document.body.append(a);
  a.click();
  a.remove();
}
