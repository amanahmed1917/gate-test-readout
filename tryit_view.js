// Draws the page: two controls, one sentence, two verdicts, one chart. All sums are in gate_logic.js.
import {MAX_MISSING, clean, edge, explain, points, result, sentence, whole} from "./gate_logic.js";

const root = document.querySelector(".tryit"), $ = s => root.querySelector(s);
const D = JSON.parse($("#counts").textContent);
const real = result(D, 0, 0);
const F = {missing: $("#missing"), missingSlide: $("#missing-slide"), share: $("#share"), shareSlide: $("#share-slide")};
let now;

function fromUrl() {
  const q = new URLSearchParams(location.search);
  return clean(parseFloat(q.get("missing")), parseFloat(q.get("back")));
}

function set(missing, share, typing) {
  const s = clean(missing, share);
  now = result(D, s.missing, s.share);
  if (typing !== F.missing) F.missing.value = s.missing;           // never overwrite the box being typed in
  if (typing !== F.share) F.share.value = s.share;
  F.missingSlide.value = s.missing; F.shareSlide.value = s.share;
  F.missingSlide.setAttribute("aria-valuetext", `${whole(s.missing)} missing players`);
  F.shareSlide.setAttribute("aria-valuetext", `${s.share}% came back`);
  const isReal = s.missing === 0, words = explain(D, now, real);
  $(".label").textContent = isReal ? "The real data" : "What-if, not data";
  $(".answer").innerHTML = sentence(now).replace("gate-40", '<span class="g40">gate-40</span>');
  $("#worse b").textContent = now.worse ? "Yes" : "No";
  $("#worse span").textContent = words.worse;
  $("#passes b").textContent = now.passes ? "Yes" : "No";
  $("#passes span").textContent = words.passes;
  $(".context").textContent = isReal ? "Add missing players above and see what changes." : words.context;
  $("#harshest").setAttribute("aria-pressed", s.missing === D.gap && s.share === 0);
  $("#real").setAttribute("aria-pressed", isReal);
  draw();
  const q = new URLSearchParams(location.search);                  // the other part of the page keeps its own setting here too
  if (isReal && s.share === 0) { q.delete("missing"); q.delete("back"); } else { q.set("missing", s.missing); q.set("back", s.share); }
  try { history.replaceState(null, "", (String(q) ? "?" + q : location.pathname) + location.hash); } catch { /* some browsers limit how often */ }
}

function draw() {
  const svg = $("svg"), W = svg.clientWidth || 600, phone = W < 560, H = 208, isReal = now.missing === 0;
  const left = [-1.5, -2.5, -4, -7].find(v => now.low > v + 0.1), right = left < -3 ? 2 : 1;
  const pad = 26, x = v => pad + (v - left) / (right - left) * (W - 2 * pad);
  const close = x(0) - x(-0.5) < 130;                              // little room: push the two line labels apart
  const nudge = close ? Math.max(0, Math.min(8, (x(0) - x(-0.5) - 14) / 2)) : 0;
  const step = left < -3 ? 1 : 0.5, axis = H - 48;
  const text = (px, y, s, cls = "", anchor = "middle") => `<text x="${px.toFixed(1)}" y="${y}" class="${cls}" text-anchor="${anchor}">${s}</text>`;
  let out = `<line class="axis" x1="${pad}" x2="${W - pad}" y1="${axis}" y2="${axis}"/>`;
  for (let v = Math.ceil(left / step) * step; v <= right + 1e-9; v += step)
    if (!(left < -3 && phone && v % 2)) out += text(x(v), axis + 19, v === 0 ? "0" : (v < 0 ? "−" : "+") + Math.abs(v).toFixed(step === 1 ? 0 : 1), "tick");
  out += text(pad, H - 6, phone ? "← Came back less" : "← Gate-40 group came back less", "tick", "start") + text(W - pad, H - 6, "More →", "tick", "end");
  out += `<line class="limit" x1="${x(-0.5)}" x2="${x(-0.5)}" y1="28" y2="${axis}"/><line class="zero" x1="${x(0)}" x2="${x(0)}" y1="28" y2="${axis}"/>`;
  out += text(x(-0.5) + nudge, 18, "My safety line, −0.5", "tick", close ? "end" : "middle") + text(x(0) - nudge, 18, "Same as gate 30", "teal", close ? "start" : "middle");
  const y = isReal ? 92 : 78;
  out += `<line class="range${isReal ? "" : " whatif"}" x1="${x(now.low)}" x2="${x(now.high)}" y1="${y}" y2="${y}"/><circle class="dot${isReal ? "" : " whatif"}" cx="${x(now.change)}" cy="${y}" r="9"/>`;
  out += text(x(now.change), y - 18, points(now.change), "big halo");
  const tight = x(now.high) - x(now.low) < 90;                    // no room under the line: put the ends beside it
  out += text(x(now.low) - (tight ? 6 : 0), y + (tight ? 5 : 24), edge(now.low), "halo", tight ? "end" : "middle") + text(x(now.high) + (tight ? 6 : 0), y + (tight ? 5 : 24), edge(now.high), "halo", tight ? "start" : "middle");
  if (!isReal) {
    out += `<line class="range quiet" x1="${x(real.low)}" x2="${x(real.high)}" y1="130" y2="130"/><circle class="dot quiet" cx="${x(real.change)}" cy="130" r="4"/>`;
    out += x(real.low) - pad > 80 ? text(x(real.low) - 10, 135, "Real data", "tick halo", "end") : text(x(real.low), 150, "Real data", "tick halo", "start");
  }
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.innerHTML = out;
  svg.setAttribute("aria-label", `Change ${points(now.change)} points, range ${edge(now.low)} to ${edge(now.high)}. Zero means no change. My safety line is minus 0.5.`);
}

const typed = el => el.value === "" ? 0 : parseFloat(el.value);
F.missing.addEventListener("input", () => set(typed(F.missing), now.share, F.missing));
F.share.addEventListener("input", () => set(now.missing, typed(F.share), F.share));
for (const el of [F.missing, F.share]) el.addEventListener("change", () => set(now.missing, now.share));   // tidy the box on leaving it
F.missingSlide.addEventListener("input", () => set(+F.missingSlide.value, now.share));
F.shareSlide.addEventListener("input", () => set(now.missing, +F.shareSlide.value));
$("#harshest").addEventListener("click", () => set(D.gap, 0));
$("#real").addEventListener("click", () => set(0, 0));
addEventListener("popstate", () => { const s = fromUrl(); set(s.missing, s.share); });
new ResizeObserver(() => now && draw()).observe($("svg"));

const start = fromUrl();
set(start.missing, start.share);
root.dataset.ready = "";
console.assert(+F.missing.max === MAX_MISSING);
