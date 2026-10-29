// Display formatting only. Null means "unavailable" and is never shown as a number.

export function sci(v, digits = 3) {
  if (v === null || v === undefined) return "unavailable";
  if (v === 0) return "0";
  const a = Math.abs(v);
  return a >= 1e-2 && a < 1e5 ? Number(v.toPrecision(digits)).toString() : v.toExponential(digits - 1);
}

export function metres(v) {
  return v === null || v === undefined ? "–" : (Math.round(v) || 0).toLocaleString("en-GB");
}

export function duration(seconds) {
  const s = Math.round(seconds);
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
  const parts = [];
  if (h) parts.push(`${h} h`);
  if (m) parts.push(`${m} min`);
  if (!h && r) parts.push(`${r} s`);
  return `${parts.join(" ") || "0 s"} (${s.toLocaleString("en-GB")} s)`;
}

// Log-scale exposure slider: 0..1000 -> 60 s .. 86 400 s.
export const sliderToSeconds = (v) => 60 * Math.pow(1440, v / 1000);
export const secondsToSlider = (s) => (1000 * Math.log(s / 60)) / Math.log(1440);

export function compass(deg) {
  const names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
  return names[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
}
