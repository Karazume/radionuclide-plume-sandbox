// HTTP calls to the Python backend. The frontend contains no physics.

function errorText(body, fallback) {
  if (!body || body.detail === undefined) return fallback;
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) {
    return body.detail.map((d) => `${d.loc.slice(1).join(".")}: ${d.msg}`).join("; ");
  }
  return JSON.stringify(body.detail);
}

async function post(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    let parsed = null;
    try { parsed = await r.json(); } catch { /* not JSON */ }
    throw new Error(errorText(parsed, `${r.status} ${r.statusText}`));
  }
  return r;
}

export async function getMeta() {
  const r = await fetch("/api/meta");
  if (!r.ok) throw new Error(`meta: ${r.status}`);
  return r.json();
}

export async function postScenario(body) {
  return (await post("/api/scenario", body)).json();
}

export async function downloadCsv(table, body) {
  const blob = await (await post(`/api/export/${table}.csv`, body)).blob();
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: `plume_${table}.csv` });
  document.body.append(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
