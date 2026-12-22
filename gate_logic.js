// The sums and the sentences for the "try to break this result" page. No page code here, so it can be tested alone.
// Same interval formula as analysis.py: each group's own rate, 95%, two-sided. Verdicts use unrounded numbers.
const Z = 1.959963984540054;
export const MAX_MISSING = 3000;

export function clean(missing, share) {
  const between = (v, top) => Math.min(top, Math.max(0, Number.isFinite(v) ? v : 0));
  return {missing: Math.round(between(missing, MAX_MISSING)), share: Math.round(between(share, 100) * 10) / 10};
}

export function result(D, missing, share) {
  const back = Math.floor(missing * share / 100 + 0.5);            // whole players, halves round up
  const p = (D.x30 + back) / (D.n30 + missing), q = D.x40 / D.n40;
  const change = 100 * (q - p);
  const half = 100 * Z * Math.sqrt(p * (1 - p) / (D.n30 + missing) + q * (1 - q) / D.n40);
  const low = change - half, high = change + half;
  return {missing, share, back, change, low, high, worse: high < 0, passes: low > -D.limit};
}

export const whole = v => v.toLocaleString("en-SG");
export function points(v, plus = true) {                           // −0.82, +0.38, and never "−0.00"
  const s = Math.abs(v).toFixed(2);
  return s === "0.00" ? s : (v < 0 ? "−" : plus ? "+" : "") + s;
}
export function edge(v) {                                          // an end that rounds onto a line it has not reached says so
  for (const [line, name] of [[0, "0"], [-0.5, "−0.5"]])
    if (Math.abs(v - line) < 0.005) return `just ${v < line ? "below" : "above"} ${name}`;
  return points(v);
}

export function sentence(r) {
  const size = Math.abs(r.change).toFixed(2);
  const what = size === "0.00" ? "The two groups came back at about the same rate"
    : `The gate-40 group came back ${r.change < 0 ? "less" : "more"}, by ${size} points`;
  const verdicts = r.worse
    ? (r.passes ? "clearly worse, yet it passes our 0.5-point rule" : "clearly worse, and it fails our 0.5-point rule")
    : (r.passes ? "not clearly worse, and it passes our 0.5-point rule" : "not clearly worse, but it still fails our 0.5-point rule");
  return `${what}: ${verdicts}.`;
}

export function explain(D, r, real) {
  const worse = r.worse ? "The whole range is below zero." : "The range reaches zero or above.";
  const passes = r.passes ? "Safe enough for retention under our rule. Not shown to be better."
    : "The range reaches past a loss of 0.5 points.";
  const flips = [];
  if (r.worse !== real.worse) flips.push("“clearly worse”");
  if (r.passes !== real.passes) flips.push("our 0.5-point rule");
  const times = r.missing / D.gap;
  const scale = r.missing === D.gap ? `exactly the ${whole(D.gap)}-player gap we saw`
    : `${times.toFixed(1) === "1.0" ? "about the same as" : `${times < 0.1 ? "under 0.1" : times.toFixed(1)} times`} the ${whole(D.gap)}-player gap we saw`;
  const context = r.missing === 0 ? "" :
    `${flips.length === 2 ? "That flips both answers. " : flips.length ? `That flips our answer on ${flips[0]}. ` : "Neither answer flips. "}`
    + `You entered ${whole(r.missing)} missing ${r.missing === 1 ? "player" : "players"}, ${scale}, with ${r.back ? whole(r.back) : "none"} coming back.`;
  return {worse, passes, context};
}
