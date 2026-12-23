// The sums and the sentences for the "Explore the test" page. No page code here, so it can be tested alone.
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

// ---- follow the players: of those who reached 20 rounds, how many reached k ----
export const FIRST = 20, LAST = 200;
export const cleanRounds = v => Math.min(LAST, Math.max(FIRST, Math.round(Number.isFinite(v) ? v : 50)));

export function reached(R, rounds) {                               // R.x30[i] = gate-30 players who reached 20 + i rounds
  const i = rounds - FIRST, p = R.x30[i] / R.x30[0], q = R.x40[i] / R.x40[0];
  const change = 100 * (q - p), half = 100 * Z * Math.sqrt(p * (1 - p) / R.x30[0] + q * (1 - q) / R.x40[0]);
  return {rounds, share30: 100 * p, share40: 100 * q, change, low: change - half, high: change + half};
}

export function story(r) {                                         // one plain sentence, and the interval behind it
  if (r.rounds === FIRST) return {answer: "Everyone here reached 20 rounds, so both groups start at 100.", detail: "Move the slider to see how many kept going."};
  const size = Math.abs(r.change).toFixed(1), who = r.change < 0 ? "gate-30" : "gate-40";
  const detail = `The 95% interval for gate 40’s lead runs from ${lead(r.low)} to ${lead(r.high)}: the true leads that fit this data reasonably well.`;
  if (r.low > 0) return {answer: `The gate-40 group is ahead, by about ${size} players in every 100.`, detail};
  if (r.high < 0) return {answer: `The gate-30 group is ahead, by about ${size} players in every 100.`, detail};
  return {answer: size === "0.0" ? "Too close to call. The two groups are level here." : `Too close to call. The ${who} group is ${size} ahead, which chance alone could explain.`, detail};
}
export const lead = v => { const s = Math.abs(v).toFixed(1); return s === "0.0" ? "just " + (v < 0 ? "below 0" : "above 0") : (v < 0 ? "−" : "+") + s; };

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
    ? (r.passes ? "clearly worse, yet it clears my safety line" : "clearly worse, and it misses my safety line")
    : (r.passes ? "not clearly worse, and it clears my safety line" : "not clearly worse, but it still misses my safety line");
  return `${what}: ${verdicts}.`;
}

export function explain(D, r, real) {
  const worse = r.worse ? "The whole range is below zero." : "The range reaches zero or above.";
  const passes = r.passes ? "Safe enough for day-7 return by my line. Not shown to be better."
    : "The range reaches past a loss of 0.5 points.";
  const flips = [];
  if (r.worse !== real.worse) flips.push("“clearly worse”");
  if (r.passes !== real.passes) flips.push("my safety line");
  const times = r.missing / D.gap;
  const scale = r.missing === D.gap ? `exactly the ${whole(D.gap)}-player gap I saw`
    : `${times.toFixed(1) === "1.0" ? "about the same as" : `${times < 0.1 ? "under 0.1" : times.toFixed(1)} times`} the ${whole(D.gap)}-player gap I saw`;
  const context = r.missing === 0 ? "" :
    `${flips.length === 2 ? "That flips both answers. " : flips.length ? `That flips the answer on ${flips[0]}. ` : "Neither answer flips. "}`
    + `You entered ${whole(r.missing)} missing ${r.missing === 1 ? "player" : "players"}, ${scale}, with ${r.back ? whole(r.back) : "none"} coming back.`;
  return {worse, passes, context};
}
