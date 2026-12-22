// The interactive page's sums against key_numbers.json.    quarto run check_tryit.js
import {clean, result, sentence, explain} from "./gate_logic.js";
const V = Object.fromEntries(Object.entries(JSON.parse(await Deno.readTextFile("data/processed/key_numbers.json"))).map(([k, d]) => [k, d.value]));
const D = {n30: V.players_30, x30: V.day7_returned_30, n40: V.players_40, x40: V.day7_returned_40, gap: V.gap, limit: 0.5};
let bad = 0;
const check = (what, ok) => { console.log(`${ok ? "PASS" : "FAIL"}  ${what}`); if (!ok) bad++; };
for (const [key, missing, share] of [["day7", 0, 0], ["harsh", V.gap, 0], ["light", V.gap, 4], ["usual", V.gap, 19]]) {
  const r = result(D, missing, share);
  check(`${key}: change, range and verdicts at ${missing} missing, ${share}% back`,
    ["change", "low", "high"].every(k => Math.abs(r[k] - V[`${key}_${k}`]) < 1e-9)
    && r.worse === (V[`${key}_clearly_worse`] === "clearly worse") && r.passes === (V[`${key}_verdict_0.5`] === "pass"));
}
const first = test => { for (let n = 0; n <= 3000; n++) if (test(result(D, n, 0))) return n; };
check(`"clearly worse" first fails at ${V.break_clearly_worse}`, first(r => !r.worse) === V.break_clearly_worse);
check(`the 0.5 rule first passes at ${V.break_rule}`, first(r => r.passes) === V.break_rule);
check("negative, about zero and positive read correctly", sentence(result(D, 0, 0)).includes("came back less, by 0.82")
  && sentence(result(D, V.break_rule, 0)).includes("about the same rate") && sentence(result(D, 3000, 0)).includes("came back more, by 0.38"));
check("a pass carries its warning", explain(D, result(D, 3000, 0), result(D, 0, 0)).passes.endsWith("Not shown to be better."));
check("odd entries are tidied", JSON.stringify([clean(NaN, NaN), clean(-5, 250), clean(9999, 0.94)]) === '[{"missing":0,"share":0},{"missing":0,"share":100},{"missing":3000,"share":0.9}]');
if (bad) Deno.exit(1);
