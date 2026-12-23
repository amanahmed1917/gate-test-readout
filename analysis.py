"""
Gate test readout: analysis.

Run from the project folder:    python analysis.py

Reads : data/raw/cookie_cats.csv             (Kaggle download, never edited, never published)
Writes: data/processed/group_counts.csv      the four counts behind everything, and median rounds
        data/processed/split_bands.csv       players per group in four bands of rounds
        data/processed/scenarios.csv         change, interval, p-value and verdicts, by scenario
        data/processed/methods.csv           three methods side by side (appendix)
        data/processed/before_gate.csv       EXPLORATORY: the day-7 change in three parts, by cut-off
        data/processed/reached.csv           EXPLORATORY: share of each group that reached k rounds, k = 20 to 200
        data/processed/cross_check.csv       these figures against the ones worked out beforehand
        data/processed/key_numbers.json      every number the text may quote, with its code line
        No userid and no player-level row is ever written.

Question: should the first gate move from level 30 to level 40, and how far can the test be trusted?

The change is always gate 40 minus gate 30, in percentage points. Negative = gate 40 did worse.
It is an average over everyone who installed, including players who never reached a gate.

The results of this dataset were already public when the decision rule was chosen, so the
decision is shown at three limits.
"""
from __future__ import annotations

import inspect
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import integrate, optimize, stats

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw" / "cookie_cats.csv"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------
# 1. Settings and assumptions
# ----------------------------------------------------------------------------
LIMIT = 0.5                      # ILLUSTRATIVE ASSUMPTION: largest day-7 loss I would accept, in points
LIMITS = (0.25, 0.5, 1.0)        # the verdict is shown at all three
PLANNED_SHARE = 0.5              # ASSUMPTION: the plan was a 50/50 split
SPLIT_CUTOFFS = (0.01, 0.0005)   # a common cut-off, and the one Microsoft describes
BANDS = ((0, 0, "0 rounds"), (1, 9, "1 to 9"), (10, 29, "10 to 29"), (30, None, "30 or more"))
Z = stats.norm.ppf(0.975)        # 95%, two-sided
Z80 = stats.norm.ppf(0.80)       # 80% power
RESAMPLES, SEED = 10_000, 20261223


# ----------------------------------------------------------------------------
# 2. The formulas (the interactive page must use the same ones)
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Result:
    """Four counts in; the change, its 95% interval and p-value out. All in points, unrounded."""
    n30: int
    x30: int
    n40: int
    x40: int

    @property
    def rate30(self): return 100 * self.x30 / self.n30

    @property
    def rate40(self): return 100 * self.x40 / self.n40

    @property
    def change(self): return self.rate40 - self.rate30

    @property
    def se(self):
        """Standard error with each group's own rate (used for the interval)."""
        p, q = self.x30 / self.n30, self.x40 / self.n40
        return 100 * math.sqrt(p * (1 - p) / self.n30 + q * (1 - q) / self.n40)

    @property
    def low(self): return self.change - Z * self.se

    @property
    def high(self): return self.change + Z * self.se

    @property
    def p(self):
        """Two-sided z-test, with the pooled rate because it assumes no difference."""
        r = (self.x30 + self.x40) / (self.n30 + self.n40)
        se0 = 100 * math.sqrt(r * (1 - r) * (1 / self.n30 + 1 / self.n40))
        return 2 * stats.norm.sf(abs(self.change / se0))

    @property
    def clearly_worse(self): return self.high < 0          # the whole interval is below zero

    def passes(self, limit=LIMIT): return self.low > -limit


def what_if(base, missing, returned=0):
    """HYPOTHETICAL: add players to gate 30, `returned` of whom came back."""
    return Result(base.n30 + missing, base.x30 + returned, base.n40, base.x40)


def first_true(test, start=0, stop=100_000):
    return next(n for n in range(start, stop) if test(n))


# --- Bayesian Beta-Binomial with flat priors, by numerical integration (no simulation noise) ---
def chance_change_below(r, d):
    """Chance that the true change (points) is below d, given flat Beta(1, 1) priors."""
    a = stats.beta(r.x30 + 1, r.n30 - r.x30 + 1)
    b = stats.beta(r.x40 + 1, r.n40 - r.x40 + 1)
    grid = np.linspace(a.mean() - 10 * a.std(), a.mean() + 10 * a.std(), 20_001)
    return float(integrate.simpson(a.pdf(grid) * b.cdf(grid + d / 100), x=grid))


def bayes_interval(r):
    f = lambda q: optimize.brentq(lambda d: chance_change_below(r, d) - q, r.change - 3, r.change + 3)
    return f(0.025), f(0.975)


def bootstrap(r):
    """Resample players within each group, 10,000 times. For a yes/no measure, redrawing n
    players and counting the yeses is exactly a binomial draw, so no player rows are needed."""
    rng = np.random.default_rng(SEED)
    d = 100 * (rng.binomial(r.n40, r.x40 / r.n40, RESAMPLES) / r.n40
               - rng.binomial(r.n30, r.x30 / r.n30, RESAMPLES) / r.n30)
    return np.percentile(d, [2.5, 97.5])


# ----------------------------------------------------------------------------
# 3. The recorder for every quotable number
# ----------------------------------------------------------------------------
NUMBERS: dict[str, dict] = {}


def record(name, value, unit, show, hypothetical=False):
    """Save a number unrounded, the way it may be written, and the code line that made it."""
    line = inspect.currentframe().f_back.f_lineno
    if isinstance(value, np.generic):
        value = value.item()
    assert name not in NUMBERS, f"{name} recorded twice"
    text = format(value, show) if not isinstance(value, str) else value
    NUMBERS[name] = {"value": value, "show": text, "unit": unit,
                     "hypothetical": hypothetical, "code": f"analysis.py:{line}"}
    return value


def record_result(prefix, r, hypothetical=False):
    for part, unit, show in (("change", "points", "+.2f"), ("low", "points", "+.2f"),
                             ("high", "points", "+.2f"), ("p", "p-value", ".2g")):
        record(f"{prefix}_{part}", getattr(r, part), unit, show, hypothetical)
    record(f"{prefix}_clearly_worse", "clearly worse" if r.clearly_worse else "not clearly worse",
           "verdict", "", hypothetical)
    for limit in LIMITS:
        record(f"{prefix}_verdict_{limit}", "pass" if r.passes(limit) else "fail", "verdict", "", hypothetical)


# ----------------------------------------------------------------------------
# 4. Load: every player, as assigned
# ----------------------------------------------------------------------------
df = pd.read_csv(RAW)
assert df["userid"].is_unique and not df.isna().any().any()
assert set(df["version"]) == {"gate_30", "gate_40"}
assert df["retention_1"].dtype == bool and df["retention_7"].dtype == bool

g = df.groupby("version").agg(players=("userid", "size"), returned_day_1=("retention_1", "sum"),
                              returned_day_7=("retention_7", "sum"), median_rounds=("sum_gamerounds", "median"))
a, b = g.loc["gate_30"], g.loc["gate_40"]
N30, N40 = int(a["players"]), int(b["players"])
TOTAL, GAP = N30 + N40, N40 - N30
day1 = Result(N30, int(a["returned_day_1"]), N40, int(b["returned_day_1"]))
day7 = Result(N30, int(a["returned_day_7"]), N40, int(b["returned_day_7"]))
g.to_csv(OUT / "group_counts.csv")

record("players_total", TOTAL, "players", ",d")
record("players_30", N30, "players", ",d")
record("players_40", N40, "players", ",d")
record("gap", GAP, "players", ",d")
record("median_rounds_30", a["median_rounds"], "rounds", ".0f")
record("median_rounds_40", b["median_rounds"], "rounds", ".0f")
for name, r in (("day1", day1), ("day7", day7)):
    record(f"{name}_returned_30", r.x30, "players", ",d")
    record(f"{name}_returned_40", r.x40, "players", ",d")
    record(f"{name}_rate_30", r.rate30, "%", ".2f")
    record(f"{name}_rate_40", r.rate40, "%", ".2f")
    record_result(name, r)
record("day7_per_1000", -10 * day7.change, "fewer returning players per 1,000 installs", ".0f")
record("day7_per_1000_30", 10 * day7.rate30, "returning players per 1,000 installs", ".0f")
record("day7_per_1000_40", 10 * day7.rate40, "returning players per 1,000 installs", ".0f")
record("day7_relative", 100 * day7.change / day7.rate30, "relative %", "+.1f")

# Holm adjustment for two measures: smallest p x 2, then the larger p, never below the first.
p_small, p_large = sorted((day7.p, day1.p))
assert p_small == day7.p
record("day7_p_holm", min(1, 2 * p_small), "p-value", ".2g")
record("day1_p_holm", min(1, max(2 * p_small, p_large)), "p-value", ".2g")

# ----------------------------------------------------------------------------
# 5. The split: is 789 players apart suspicious, and where is the gap?
# ----------------------------------------------------------------------------
split = stats.chisquare([N30, N40], [TOTAL * PLANNED_SHARE, TOTAL * (1 - PLANNED_SHARE)])
record("split_chi2", split.statistic, "chi-square", ".2f")
record("split_p", split.pvalue, "p-value", ".4f")
record("split_usual_gap", Z * math.sqrt(TOTAL), "players (95% of 50/50 splits stay within this)", ",.0f")

rounds = df["sum_gamerounds"]
rows = []
for lo, hi, label in BANDS:
    inside = (rounds >= lo) & (rounds <= (hi if hi is not None else rounds.max()))
    n30 = int((inside & (df["version"] == "gate_30")).sum())
    n40 = int((inside & (df["version"] == "gate_40")).sum())
    rows.append({"rounds": label, "gate_30": n30, "gate_40": n40, "gap": n40 - n30,
                 "gap_pct_of_band": 100 * (n40 - n30) / (n30 + n40)})
bands = pd.DataFrame(rows)
assert bands["gate_30"].sum() == N30 and bands["gate_40"].sum() == N40
bands.to_csv(OUT / "split_bands.csv", index=False, float_format="%.4f")
mix = stats.chi2_contingency(bands[["gate_30", "gate_40"]].to_numpy(), correction=False)
assert mix.dof == 3
for key, row in zip(("0", "1_9", "10_29", "30_up"), rows):
    record(f"band_{key}_gap", row["gap"], "players", "+,d")
    record(f"band_{key}_gap_pct", row["gap_pct_of_band"], "% of the band", "+.2f")
record("gap_pct", 100 * GAP / TOTAL, "% of all players", "+.2f")
record("gap_below_30_rounds", int(bands["gap"].iloc[:3].sum()), "players", "+,d")
record("mix_chi2", mix.statistic, "chi-square, 3 degrees of freedom", ".2f")
record("mix_p", mix.pvalue, "p-value", ".2f")

# ----------------------------------------------------------------------------
# 6. Stress tests and breaking points (HYPOTHETICAL: none of these players is in the file)
# ----------------------------------------------------------------------------
harsh = what_if(day7, GAP, 0)                                   # add 789 non-returners to gate 30
mirror = Result(day7.n30, day7.x30, day7.n40 - GAP, day7.x40)   # drop 789 non-returners from gate 40
assert harsh.n30 == harsh.n40 and mirror.n30 == mirror.n40
usual_returners = round(GAP * day7.x30 / day7.n30)
usual = what_if(day7, GAP, usual_returners)
# The gap sits below 30 rounds, so the missing players may have been light players, who rarely
# return. Both groups pooled. A rough guide: playing few rounds is partly a result of not returning.
light_rate = 100 * df.loc[rounds < 30, "retention_7"].mean()
light_returners = round(GAP * light_rate / 100)
light = what_if(day7, GAP, light_returners)
record("light_rate", light_rate, "% of players with under 30 rounds, both groups pooled", ".0f")
record("light_returners", light_returners, "of the 789, at the under-30-rounds return rate", ",d", True)
for name, r in (("harsh", harsh), ("mirror", mirror), ("usual", usual), ("light", light)):
    record_result(name, r, hypothetical=True)
record("usual_returners", usual_returners, "of the 789, at the usual return rate", ",d", True)
record("returners_restoring_clearly_worse",
       first_true(lambda k: what_if(day7, GAP, k).clearly_worse), "of the 789", ",d", True)
record("break_clearly_worse", first_true(lambda n: not what_if(day7, n).clearly_worse),
       "missing players, none returned", ",d", True)
record("break_rule", first_true(lambda n: what_if(day7, n).passes()),
       "missing players, none returned", ",d", True)
record("break_rule_vs_gap", NUMBERS["break_rule"]["value"] / GAP, "times the gap I saw", ".1f", True)
# The 789 is itself noisy: a fair split could have hidden up to about 590 more missing players.
record("gap_plus_chance", GAP + NUMBERS["split_usual_gap"]["value"], "missing players", ",.0f", True)

scenarios = {"main result": day7, "harshest case": harsh, "mirror case": mirror}
pd.DataFrame([{"scenario": k, "players_30": r.n30, "returned_30": r.x30, "players_40": r.n40,
               "returned_40": r.x40, "change": r.change, "low": r.low, "high": r.high, "p": r.p,
               "clearly_worse": r.clearly_worse, **{f"passes_{m}": r.passes(m) for m in LIMITS}}
              for k, r in scenarios.items()]).to_csv(OUT / "scenarios.csv", index=False, float_format="%.6f")

# ----------------------------------------------------------------------------
# 7. How strict the rule is, and what the test was too small to show
#    Properties of the DESIGN: sample sizes plus gate 30's rate. Not "observed power".
# ----------------------------------------------------------------------------
p0 = day7.x30 / day7.n30                                        # both groups at gate 30's rate
se_equal = 100 * math.sqrt(p0 * (1 - p0) * (1 / N30 + 1 / N40))
record("half_width_if_equal", Z * se_equal, "points", ".2f", True)
record("chance_pass_if_equal", 100 * stats.norm.cdf(LIMIT / se_equal - Z), "%", ".0f", True)
record("smallest_detectable", (Z + Z80) * se_equal, "points", ".2f")
p1 = p0 - LIMIT / 100
record("n_detect_half_point", math.ceil((Z + Z80) ** 2 * (p0 * (1 - p0) + p1 * (1 - p1)) / (LIMIT / 100) ** 2),
       "players per group", ",d")
record("n_pass_if_equal", math.ceil((Z + Z80) ** 2 * 2 * p0 * (1 - p0) / (LIMIT / 100) ** 2),
       "players per group", ",d")

# ----------------------------------------------------------------------------
# 8. Appendix: three methods, and the one extreme player
#    Every chance below assumes the groups are otherwise comparable.
# ----------------------------------------------------------------------------
methods = []
for name, r, hyp in (("day7", day7, False), ("harsh", harsh, True)):
    boot, bayes = bootstrap(r), bayes_interval(r)
    record(f"{name}_chance_30_better", 100 * chance_change_below(r, 0), "%", ".1f", hyp)
    record(f"{name}_chance_loss_over_half", 100 * chance_change_below(r, -LIMIT), "%", ".0f", hyp)
    for method, (lo, hi) in (("z-test", (r.low, r.high)), ("bootstrap", boot), ("bayesian", bayes)):
        methods.append({"scenario": name, "method": method, "low": lo, "high": hi})
        if method != "z-test":
            record(f"{name}_{method}_low", lo, "points", "+.2f", hyp)
            record(f"{name}_{method}_high", hi, "points", "+.2f", hyp)
pd.DataFrame(methods).to_csv(OUT / "methods.csv", index=False, float_format="%.6f")

rest = df[rounds < rounds.max()]
assert len(rest) == TOTAL - 1
c = rest.groupby("version")["retention_7"].agg(["size", "sum"]).astype(int)
no_extreme = Result(*c.loc["gate_30"], *c.loc["gate_40"])
record("most_rounds", rounds.max(), "rounds by one player", ",d")
record_result("no_extreme", no_extreme)

# ----------------------------------------------------------------------------
# 9. EXPLORATORY, done after seeing the data: how much of the change may have nothing to do with the gate?
#
#    ASSUMPTION: players with under 30 rounds never met a gate. Then the gate cannot change who
#    reaches 30 rounds, which is the only reason rule 8 is relaxed here. Rounds are not levels,
#    so this is a clue about the drop and not proof of its cause.
#
#    change = (difference in shares) x (average rates) + (average shares) x (difference in rates),
#    with the plain average of the two groups as weights, so the three parts add up exactly.
# ----------------------------------------------------------------------------
def before_gate(cutoff):
    is_light = rounds < cutoff
    t = df.groupby(["version", is_light])["retention_7"].agg(["size", "sum"]).astype(int)
    lt = Result(*t.loc[("gate_30", True)], *t.loc[("gate_40", True)])
    hv = Result(*t.loc[("gate_30", False)], *t.loc[("gate_40", False)])
    s30, s40 = lt.n30 / N30, lt.n40 / N40
    share = (s30 + s40) / 2
    parts = {
        "mix": (s40 - s30) * ((lt.rate30 + lt.rate40) / 2 - (hv.rate30 + hv.rate40) / 2),
        "light": share * lt.change,
        "heavy": (1 - share) * hv.change,
    }
    assert abs(sum(parts.values()) - day7.change) < 1e-9, "the three parts do not add up"
    w = (lt.n30 + lt.n40) / TOTAL                      # both groups weighted to the pooled mix
    same = w * lt.change + (1 - w) * hv.change
    se = math.hypot(w * lt.se, (1 - w) * hv.se)
    return parts, lt, hv, (same, same - Z * se, same + Z * se), (100 * s30, 100 * s40)


table = []
for cutoff in (20, 25, 30, 35):                        # at 35, some gate-30 players may have met the gate
    parts, lt, hv, same, shares = before_gate(cutoff)
    table.append({"cutoff_rounds": cutoff, "share_light_30": shares[0], "share_light_40": shares[1], **parts,
                  "before_gate": parts["mix"] + parts["light"], "total": day7.change,
                  "same_mix": same[0], "same_mix_low": same[1], "same_mix_high": same[2]})
    for k, v in parts.items():
        record(f"explore_{cutoff}_{k}", v, "points of the day-7 change (exploratory)", "+.2f")
    record(f"explore_{cutoff}_before_gate", parts["mix"] + parts["light"], "points (exploratory)", "+.2f")
    if cutoff == 30:
        main_parts, same_mix = parts, same
        record("explore_share_light_30", shares[0], "% of gate 30 (exploratory)", ".1f")
        record("explore_share_light_40", shares[1], "% of gate 40 (exploratory)", ".1f")
        for name, r in (("light", lt), ("heavy", hv)):
            record(f"explore_change_{name}", r.change, "points (exploratory)", "+.2f")
            record(f"explore_change_{name}_low", r.low, "points (exploratory)", "+.2f")
            record(f"explore_change_{name}_high", r.high, "points (exploratory)", "+.3f" if name == "light" else "+.2f")
        for k, v in zip(("", "_low", "_high"), same):
            record(f"explore_same_mix{k}", v, "points (exploratory)", "+.2f")
        light30, heavy30 = lt, hv
spread = [abs(t["before_gate"]) for t in table]       # "0.37 to 0.50 points, depending on the cut-off"
record("explore_before_gate_least", min(spread), "points of the drop, lowest of four cut-offs (exploratory)", ".2f")
record("explore_before_gate_most", max(spread), "points of the drop, highest of four cut-offs (exploratory)", ".2f")
pd.DataFrame(table).to_csv(OUT / "before_gate.csv", index=False, float_format="%.4f")

# ----------------------------------------------------------------------------
# 10. EXPLORATORY, done after seeing the data: how far did players get?
#
#     Among players who reached 20 rounds, the share of each group that reached k rounds.
#     ASSUMPTION: a player with 20 rounds had not reached level 30, so both groups had played the
#     same game until then. Rounds are not levels. Never compares day-7 return, so rule 8 stands.
# ----------------------------------------------------------------------------
START, STOP = 20, 200
sorted_rounds = {v: np.sort(rounds[df["version"] == v].to_numpy()) for v in ("gate_30", "gate_40")}
got_to = lambda version, k: int(len(sorted_rounds[version]) - np.searchsorted(sorted_rounds[version], k))   # players with k rounds or more


def reached(k, start=START):
    """Result() works for any yes/no measure: here 'came back' means 'reached k rounds'."""
    return Result(got_to("gate_30", start), got_to("gate_30", k), got_to("gate_40", start), got_to("gate_40", k))


call = lambda r: "too close to call" if r.low <= 0 <= r.high else ("ahead" if r.change > 0 else "behind")
curve = {k: reached(k) for k in range(START, STOP + 1)}
pd.DataFrame([{"rounds": k, "reached_30": r.x30, "reached_40": r.x40, "change": r.change, "low": r.low,
               "high": r.high, "gate_40_is": call(r)} for k, r in curve.items()]).to_csv(OUT / "reached.csv", index=False, float_format="%.4f")
E = "(exploratory)"
record("far_start_30", curve[START].n30, f"players who reached 20 rounds {E}", ",d")
record("far_start_40", curve[START].n40, f"players who reached 20 rounds {E}", ",d")
for k in (30, 40, 50, 75, 100, 150):
    r = curve[k]
    record(f"far_{k}_30", r.rate30, f"% of those who reached 20 rounds {E}", ".2f")
    record(f"far_{k}_40", r.rate40, f"% of those who reached 20 rounds {E}", ".2f")
    record(f"far_{k}_per_100_30", r.rate30, f"of every 100 who reached 20 rounds {E}", ".0f")
    record(f"far_{k}_per_100_40", r.rate40, f"of every 100 who reached 20 rounds {E}", ".0f")
    for part in ("change", "low", "high"):
        record(f"far_{k}_{part}", getattr(r, part), f"points {E}", "+.2f")
record("far_50_extra", curve[50].change, f"extra players per 100 {E}", "+.1f")
peak = max(curve, key=lambda k: curve[k].change)
record("far_peak_rounds", peak, f"rounds, where the lead is largest {E}", ".0f")
record("far_peak_change", curve[peak].change, f"points {E}", "+.2f")
ahead = [k for k, r in curve.items() if call(r) == "ahead"]
record("far_ahead_from", min(ahead), f"rounds, first point where the lead is clear {E}", ".0f")
record("far_ahead_to", max(ahead), f"rounds, last point where the lead is clear {E}", ".0f")
for start in (25, 30):                                          # the same comparison from other starting points
    r = reached(50, start)
    for part in ("change", "low", "high"):
        record(f"far_50_from_{start}_{part}", getattr(r, part), f"points {E}", "+.2f")
# The peak was picked after looking at many points, so give it a much wider range: Bonferroni over all of them.
Z_all = stats.norm.ppf(1 - 0.05 / 2 / (STOP - START))
record("far_50_low_all_points", curve[50].change - Z_all * curve[50].se, f"points, allowing for all 180 comparisons {E}", "+.2f")
record("far_50_high_all_points", curve[50].change + Z_all * curve[50].se, f"points, allowing for all 180 comparisons {E}", "+.2f")
# And the same milestones out of everyone who installed, with no starting point chosen at all.
for k in (20, 50, 150):
    r = reached(k, 0)
    assert (r.n30, r.n40) == (N30, N40)
    for part in ("change", "low", "high"):
        record(f"all_reached_{k}_{part}", getattr(r, part), f"points, of all installs {E}", "+.2f")
# Average rounds, without the one extreme player
m = rest.groupby("version")["sum_gamerounds"].agg(["mean", "var", "size"])
mean30, mean40 = m.loc["gate_30", "mean"], m.loc["gate_40", "mean"]
se_mean = math.sqrt((m["var"] / m["size"]).sum())
record("mean_rounds_30", mean30, "rounds per player, without the one extreme player", ".2f")
record("mean_rounds_40", mean40, "rounds per player, without the one extreme player", ".2f")
for name, v in (("change", mean40 - mean30), ("low", mean40 - mean30 - Z * se_mean), ("high", mean40 - mean30 + Z * se_mean)):
    record(f"mean_rounds_{name}", v, "rounds", "+.2f")

# ----------------------------------------------------------------------------
# 11. Wording guards: if one of these fails, the sentences built on it are wrong
# ----------------------------------------------------------------------------
assert day7.clearly_worse, "'clearly worse' no longer holds for the main result"
assert not harsh.clearly_worse and not mirror.clearly_worse, "'clearly worse' now survives the stress tests"
assert not any(r.passes(0.5) for r in scenarios.values()), "'fails the 0.5 rule' no longer holds everywhere"
assert harsh.passes(1.0) and not mirror.passes(1.0), "'too close to call at 1.0' no longer holds"
assert not day1.clearly_worse and day1.high > 0, "day 1 is no longer 'not clear'"
assert SPLIT_CUTOFFS[1] < split.pvalue < SPLIT_CUTOFFS[0], "the two cut-offs no longer disagree"
assert Z * se_equal > LIMIT, "two identical groups would no longer fail the 0.5 rule"
assert usual.clearly_worse and abs(usual.change - day7.change) < 0.01, "'would barely move' no longer holds"
assert light.clearly_worse and light.change - day7.change > 0.2, "at 4% the change no longer shrinks noticeably"
assert main_parts["mix"] < 0 and main_parts["light"] < 0, "'part of the gap may have nothing to do with the gate' no longer holds"
assert all(0.4 < v / abs(day7.change) < 0.65 for v in spread), "'about half may have nothing to do with the gate' fails"
assert same_mix[2] < 0 and same_mix[1] < -LIMIT, "with the same mix, the main verdicts no longer hold"
assert round(-10 * day7.change) == 8 == round(10 * day7.rate30) - round(10 * day7.rate40), "'8 fewer per 1,000' no longer holds"
assert call(curve[30]) == call(curve[150]) == "too close to call", "'level at 30 rounds, too close to call at 150' fails"
assert all(call(curve[k]) == "ahead" for k in (40, 50, 75, 100)), "'more kept going past 30 rounds' fails"
assert 45 <= peak <= 55 and 30 < min(ahead) <= 40 and 100 <= max(ahead) < 150, "'peaked near 50 and had faded by 150' fails"
assert NUMBERS["mean_rounds_low"]["value"] < 0 < NUMBERS["mean_rounds_high"]["value"], "average rounds now differ"
assert reached(50, 25).low > 0 and reached(50, 30).low > 0, "the lead at 50 depends on the starting point"
assert NUMBERS["break_rule"]["value"] > NUMBERS["gap_plus_chance"]["value"]
for m in LIMITS:
    assert no_extreme.passes(m) == day7.passes(m)

# ----------------------------------------------------------------------------
# 12. Cross-check against figures worked out separately from published totals
# ----------------------------------------------------------------------------
N = {k: v["value"] for k, v in NUMBERS.items()}
pts = lambda r: f"{r.change:.2f}, {r.low:+.2f} to {r.high:+.2f}, p = "
verdicts = lambda r: " / ".join("pass" if r.passes(m) else "fail" for m in LIMITS)
CHECKS = [
    ("Players: total, gate 30, gate 40", "90,189 / 44,700 / 45,489", f"{TOTAL:,} / {N30:,} / {N40:,}"),
    ("Split test against 50/50", "6.90, p = 0.0086", f"{split.statistic:.2f}, p = {split.pvalue:.4f}"),
    ("Usual gap by chance (within about)", "590", f"{round(N['split_usual_gap'], -1):.0f}"),
    ("Day-1 retention", "44.82% / 44.23%", f"{day1.rate30:.2f}% / {day1.rate40:.2f}%"),
    ("Day-1 change, interval, p", "-0.59, -1.24 to +0.06, p = 0.074", pts(day1) + f"{day1.p:.3f}"),
    ("Day-7 returners", "8,502 / 8,279", f"{day7.x30:,} / {day7.x40:,}"),
    ("Day-7 retention", "19.02% / 18.20%", f"{day7.rate30:.2f}% / {day7.rate40:.2f}%"),
    ("Day-7 change, interval, p", "-0.82, -1.33 to -0.31, p = 0.0016", pts(day7) + f"{day7.p:.4f}"),
    ("Holm-adjusted p: day 7, day 1", "0.0031 / 0.074", f"{N['day7_p_holm']:.4f} / {N['day1_p_holm']:.3f}"),
    ("Chance gate 30 is better, day 7", "99.9%", f"{N['day7_chance_30_better']:.1f}%"),
    ("Chance the loss exceeds 0.5 points", "89%", f"{N['day7_chance_loss_over_half']:.0f}%"),
    ("Harshest case: change, interval, p", "-0.49, -0.99 to +0.01, p = 0.057", pts(harsh) + f"{harsh.p:.3f}"),
    ("Mirror case: change, interval, p", "-0.50, -1.01 to +0.01, p = 0.056", pts(mirror) + f"{mirror.p:.3f}"),
    ("Harshest case: 30 better / loss over 0.5", "97% / 48%",   # first given as 49%; Aman accepted 48% on 23 Dec 2026
     f"{N['harsh_chance_30_better']:.0f}% / {N['harsh_chance_loss_over_half']:.0f}%"),
    ("Verdicts 0.25 / 0.5 / 1.0, main", "fail / fail / fail", verdicts(day7)),
    ("Verdicts 0.25 / 0.5 / 1.0, harshest", "fail / fail / pass (-0.994)", f"{verdicts(harsh)} ({harsh.low:.3f})"),
    ("Verdicts 0.25 / 0.5 / 1.0, mirror", "fail / fail / fail (-1.011)", f"{verdicts(mirror)} ({mirror.low:.3f})"),
    ("Missing until 'clearly worse' fails", "755", f"{N['break_clearly_worse']:,}"),
    ("Missing until gate 40 passes 0.5", "2,010", f"{N['break_rule']:,}"),
    ("With 8 of 789 back, clearly worse again?", "yes", "yes" if what_if(day7, GAP, 8).clearly_worse else "no"),
    ("Half-width if rates were equal", "0.51", f"{N['half_width_if_equal']:.2f}"),
    ("Chance of passing 0.5 if truly equal", "48%", f"{N['chance_pass_if_equal']:.0f}%"),
    ("Smallest detectable day-7 change", "0.73", f"{N['smallest_detectable']:.2f}"),
    ("Per group: detect 0.5 / pass if equal", "96,000 / 97,000",
     f"{round(N['n_detect_half_point'], -3):,} / {round(N['n_pass_if_equal'], -3):,}"),
    ("Exploratory: mix / under 30 / 30 or more", "-0.29 / -0.21 / -0.32",
     " / ".join(f"{v:.2f}" for v in main_parts.values())),
    ("Exploratory: change under 30 rounds", "-0.33, -0.65 to -0.001",
     f"{light30.change:.2f}, {light30.low:.2f} to {light30.high:.3f}"),
    ("Exploratory: change at 30 or more", "-0.87, -1.94 to +0.19",
     f"{heavy30.change:.2f}, {heavy30.low:+.2f} to {heavy30.high:+.2f}"),
    ("Exploratory: change with the same mix", "-0.53, -0.97 to -0.09",
     f"{same_mix[0]:.2f}, {same_mix[1]:+.2f} to {same_mix[2]:+.2f}"),
    ("Reached 20 rounds: gate 30, gate 40", "20,736 / 20,684", f"{curve[20].n30:,} / {curve[20].n40:,}"),
    *[(f"Of those, reached {k} rounds", want, f"{curve[k].rate30:.2f}% / {curve[k].rate40:.2f}%, {curve[k].change:+.2f} ({curve[k].low:+.2f} to {curve[k].high:+.2f})")
      for k, want in ((30, "80.32% / 80.32%, -0.01 (-0.77 to +0.76)"), (40, "65.42% / 66.85%, +1.43 (+0.51 to +2.34)"),
                      (50, "54.63% / 57.22%, +2.59 (+1.63 to +3.54)"), (75, "38.84% / 40.52%, +1.68 (+0.74 to +2.63)"),
                      (100, "29.75% / 30.69%, +0.95 (+0.06 to +1.83)"), (150, "18.92% / 19.15%, +0.22 (-0.53 to +0.98)"))],
    ("Average rounds, without the extreme player", "51.34 / 51.30 (-1.38 to +1.30)",
     f"{mean30:.2f} / {mean40:.2f} ({N['mean_rounds_low']:+.2f} to {N['mean_rounds_high']:+.2f})"),
    ("Lead at 50 rounds, starting from 25 / 30", "+3.07 / +3.23", f"{reached(50, 25).change:+.2f} / {reached(50, 30).change:+.2f}"),
]
cross = pd.DataFrame(CHECKS, columns=["check", "expected", "from_raw_file"])
cross["result"] = np.where(cross["expected"] == cross["from_raw_file"], "PASS", "FAIL")
cross.to_csv(OUT / "cross_check.csv", index=False)
(OUT / "key_numbers.json").write_text(json.dumps(NUMBERS, indent=2) + "\n")

if __name__ == "__main__":
    pd.set_option("display.width", 200, "display.max_colwidth", 60, "display.max_columns", 30)
    print(cross.to_string(index=False))
    print("\n", bands.to_string(index=False, float_format="%.2f"))
    print(f"\nmix of bands: chi-square {mix.statistic:.2f}, 3 df, p = {mix.pvalue:.3f}\n")
    for k, v in NUMBERS.items():
        print(f"{k:<38}{v['value']!s:<24}{v['show']:<20}{v['unit']}")
    if (cross["result"] == "FAIL").any():
        sys.exit("STOP: a figure differs from the cross-check. Explain it; do not adjust code to match.")
