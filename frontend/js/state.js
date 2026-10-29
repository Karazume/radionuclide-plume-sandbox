// One shared scenario state. Every view renders `state.results`, which always belongs to the
// request numbered `state.results.request_id`. Edits mark the results stale until the response
// for the latest request arrives; responses to superseded requests are dropped.
import { postScenario } from "./api.js";

export const state = {
  meta: null,
  scenario: null,
  views: { sampling_height_m: 0, crosswind_x_m: 1000 },
  results: null,
  stale: true,
  error: null,
  seq: 0,
};

const listeners = new Set();
export function subscribe(fn) { listeners.add(fn); }
function emit() { for (const fn of listeners) fn(state); }

let timer = null;
export function update(scenarioPatch = {}, viewPatch = {}) {
  state.scenario = { ...state.scenario, ...scenarioPatch };
  state.views = { ...state.views, ...viewPatch };
  state.stale = true;
  state.error = null;
  state.seq += 1;
  emit();
  clearTimeout(timer);
  timer = setTimeout(recompute, 120);
}

export async function recompute() {
  const id = state.seq;
  const body = { request_id: id, scenario: state.scenario, views: state.views };
  try {
    const res = await postScenario(body);
    if (res.request_id !== state.seq) return; // superseded by a newer edit
    state.results = res;
    state.stale = false;
  } catch (err) {
    if (id !== state.seq) return;
    state.error = err.message;
  }
  emit();
}

export function requestBody() {
  return { scenario: state.scenario, views: state.views };
}
