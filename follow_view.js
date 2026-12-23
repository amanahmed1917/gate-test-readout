// "Follow the players": one question, two numbers, one sentence, and a marker on the curve. The sums are in gate_logic.js.
import {FIRST, LAST, cleanRounds, reached, story} from "./gate_logic.js";

const root = document.querySelector(".follow"), $ = s => root.querySelector(s);
const R = JSON.parse($("#reached").textContent);
const ALL = Array.from({length: LAST - FIRST + 1}, (_, i) => reached(R, FIRST + i));
const box = $("#rounds"), slide = $("#rounds-slide"), svg = $("svg");
const THUMB = 24, TOP = 4.1, BOTTOM = -1.5;                          // the curve lines up with the slider's handle
let now;

const at = k => (k - FIRST) / (LAST - FIRST);
$(".scale").innerHTML = [20, 50, 100, 150, 200].map(k => `<span style="left:calc(${THUMB / 2}px + ${at(k)} * (100% - ${THUMB}px))">${k}${k === 200 ? " rounds" : ""}</span>`).join("");

function set(rounds, typing) {
  now = ALL[cleanRounds(rounds) - FIRST];
  if (!typing) box.value = now.rounds;                               // never overwrite the box being typed in
  slide.value = now.rounds;
  slide.setAttribute("aria-valuetext", `${now.rounds} rounds`);
  const show = v => now.rounds === FIRST ? "100" : v.toFixed(1), words = story(now);
  $(".g30 b").textContent = show(now.share30); $(".g40 b").textContent = show(now.share40);
  $(".answer").innerHTML = words.answer.replace(/The gate-(30|40) group/, (all, g) => `The <span class="g${g}">gate-${g}</span> group`);
  $(".context").textContent = words.detail;
  draw();
  const q = new URLSearchParams(location.search);
  now.rounds === 50 ? q.delete("rounds") : q.set("rounds", now.rounds);
  try { history.replaceState(null, "", (String(q) ? "?" + q : location.pathname) + location.hash); } catch { /* some browsers limit how often */ }
}

function draw() {
  const W = svg.clientWidth || 600, H = svg.clientHeight || 260;
  const x = k => THUMB / 2 + at(k) * (W - THUMB), y = v => (TOP - v) / (TOP - BOTTOM) * H, p = (k, v) => `${x(k).toFixed(1)},${y(v).toFixed(1)}`;
  const clear = ALL.filter(r => r.low > 0);
  const band = [...ALL.map(r => p(r.rounds, r.high)), ...ALL.toReversed().map(r => p(r.rounds, r.low))].join(" ");
  const area = [p(clear[0].rounds, 0), ...clear.map(r => p(r.rounds, r.change)), p(clear.at(-1).rounds, 0)].join(" ");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.innerHTML = `<defs><pattern id="stripes" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" class="amber"/><rect width="1.2" height="5" class="amber-line"/></pattern></defs>
    <polygon class="band" points="${band}"/><polygon fill="url(#stripes)" points="${area}"/><line class="same" x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}"/>
    <polyline class="curve" points="${ALL.map(r => p(r.rounds, r.change)).join(" ")}"/>
    <line class="here" x1="${x(now.rounds)}" x2="${x(now.rounds)}" y1="${y(now.change)}" y2="${H}"/><circle class="spot" cx="${x(now.rounds)}" cy="${y(now.change)}" r="9"/>`;
  svg.setAttribute("aria-label", `Gate 40's lead by rounds played. ${story(now).answer}`);
}

const start = () => set(parseFloat(new URLSearchParams(location.search).get("rounds") ?? 50));
box.addEventListener("input", () => { if (box.value !== "" && +box.value >= FIRST) set(+box.value, true); });
box.addEventListener("change", () => set(box.value === "" ? 50 : +box.value));
slide.addEventListener("input", () => set(+slide.value));
addEventListener("popstate", start);
new ResizeObserver(() => now && draw()).observe(svg);
start();
root.dataset.ready = "";
