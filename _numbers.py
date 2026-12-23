"""Numbers for the landing page, slides, memo and interactive page. Every figure comes from here.

Source: data/processed/key_numbers.json, written by analysis.py. This file only formats.
The asserts guard the wording: if the data stops supporting a sentence, rendering stops.
"""
import json
from html import escape
from pathlib import Path

_K = json.loads((Path(__file__).resolve().parent / "data" / "processed" / "key_numbers.json").read_text())
V = {k: d["value"] for k, d in _K.items()}


def n(key):
    """The number as analysis.py says it may be written, with a true minus sign."""
    return _K[key]["show"].replace("-", "−")


def size(key):                                  # sign dropped: the sentence says "less" or "fewer"
    return _K[key]["show"].lstrip("+-")


def rng(prefix):                                # "−1.33 to −0.31"
    return f"{n(prefix + '_low')} to {n(prefix + '_high')}"


def figure(file, sub, alt, source="Source: Cookie Cats A/B test, Kaggle."):
    """The memo's chart, with its own drawing for a phone."""
    return (f'<figure><figcaption>{sub}</figcaption><picture><source media="screen and (max-width: 720px)" srcset="figures/phone/{file}">'
            f'<img src="figures/memo/{file}" alt="{escape(alt)}"></picture>'
            + (f'<p class="source">{escape(source)}</p>' if source else '') + '</figure>')


def table(head, rows, bold=()):
    """First column = row name. Rows listed in `bold` are emphasised."""
    cells = lambda r: "".join(f"<td>{c}</td>" for c in r[1:])
    body = "".join(f'<tr{" class=\"example\"" if i in bold else ""}><th>{r[0]}</th>{cells(r)}</tr>' for i, r in enumerate(rows))
    return f'<table class="grid"><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{body}</tbody></table>'


SCENARIOS = (("Real data", "day7"), ("Harshest check", "harsh"), ("Mirror check", "mirror"))
LIMITS = ("0.25", "0.5", "1.0")


def verdicts():
    """Does gate 40 clear my safety line, at three settings? Judged on unrounded numbers in analysis.py."""
    word = {"pass": "just clears", "fail": "misses"}
    cell = lambda key, m: "just misses" if (key, m) == ("mirror", "1.0") else word[V[f"{key}_verdict_{m}"]]
    return table(("Biggest loss allowed, points", *LIMITS), [(label, *(cell(key, m) for m in LIMITS)) for label, key in SCENARIOS])


def before_gate():
    cuts = (20, 25, 30, 35)
    line = lambda label, part: (label, *(n(f"explore_{c}_{part}") for c in cuts))
    return table(("Light means fewer rounds than", *map(str, cuts)),
                 [line("Different share of light players", "mix"), line("Light players came back less", "light"),
                  line("<b>May have nothing to do with the gate</b> (sum of the two)", "before_gate"), line("Heavier players came back less", "heavy")], bold=(2,))


def bands():
    names = (("0 rounds", "0"), ("1 to 9", "1_9"), ("10 to 29", "10_29"), ("30 or more", "30_up"))
    return table(("Rounds played", "Extra gate-40 players", "% of the band"), [(label, n(f"band_{k}_gap"), n(f"band_{k}_gap_pct")) for label, k in names])


def starts():
    row = lambda label, k: (label, n(f"{k}_change"), rng(k))
    return table(("Gate 40’s lead at 50 rounds, of players who reached", "Points", "95% interval"),
                 [row("20 rounds", "far_50"), row("25 rounds", "far_50_from_25"), row("30 rounds", "far_50_from_30")])


def measures():
    row = lambda label, k: (label, n(f"{k}_change"), rng(k), n(f"{k}_p"), n(f"{k}_p_holm"))
    return table(("", "Change", "95% interval", "p", "p, adjusted"), [row("Day 7", "day7"), row("Day 1", "day1")])


def methods():
    row = lambda label, m: (label, rng(f"day7{m}"), rng(f"harsh{m}"))
    return table(("95% interval, day 7", "Real data", "Harshest check"),
                 [row("z-test", ""), row("Bootstrap", "_bootstrap"), row("Bayesian", "_bayesian")])


# ---- how far players got ------------------------------------------------------------------------
assert V["far_30_low"] < 0 < V["far_30_high"] and abs(V["far_30_change"]) < 0.05     # "level at 30 rounds"
assert V["far_50_low"] > 0 and V["far_150_low"] < 0 < V["far_150_high"]              # "ahead at 50", "too close to call at 150"
assert 30 < V["far_ahead_from"] < 50 < V["far_ahead_to"] < 150                       # "for a while"
assert f"{V['far_50_40']:.1f}" == "57.2" and f"{V['far_50_30']:.1f}" == "54.6" and n("far_50_extra") == "+2.6"
assert round(V["mean_rounds_30"]) == round(V["mean_rounds_40"])                      # "the same average"

# ---- the wording every piece relies on ----------------------------------------------------------
assert V["day7_clearly_worse"] == "clearly worse"
assert V["harsh_clearly_worse"] == V["mirror_clearly_worse"] == "not clearly worse"
assert {V[f"{s}_verdict_0.5"] for s in ("day7", "harsh", "mirror", "light")} == {"fail"}
assert n("day7_per_1000") == "8"
assert V["gap"] > V["split_usual_gap"]                                       # "a warning sign"
assert V["gap_below_30_rounds"] >= V["gap"] and V["band_30_up_gap"] <= 0     # "the whole gap is below 30 rounds"
assert V["explore_share_light_40"] > V["explore_share_light_30"]             # "more light players"
assert V["explore_change_light"] < 0                                         # "light players came back slightly less"
assert 0.4 < V["explore_before_gate_least"] / 0.82 and V["explore_before_gate_most"] / 0.82 < 0.65   # "about half"
assert (round(V["explore_before_gate_least"] * 10), round(V["explore_before_gate_most"] * 10)) == (4, 5)     # the 8 squares: 4, a 5th, and 3
assert V["all_reached_20_high"] < 0 < V["all_reached_50_low"]                # fewer gate-40 installs reached 20 rounds, more reached 50
assert 2 < V["n_pass_if_equal"] / V["players_30"] < 2.3                      # "about twice as many players"
assert V["harsh_verdict_1.0"] == "pass" and V["mirror_verdict_1.0"] == "fail"  # "just passes", "just fails"
assert abs(V["harsh_low"] + 1) < 0.02 and abs(V["mirror_low"] + 1) < 0.02
assert V["break_clearly_worse"] < V["gap"] < V["break_rule"]
assert V["returners_restoring_clearly_worse"] <= 8                           # "if just 8 of the 789 had come back"
assert V["light_clearly_worse"] == "clearly worse"
assert V["split_p"] < 0.01 and V["split_p"] > 0.0005                         # the two cut-offs disagree
assert round(V["n_detect_half_point"], -3) == 96_000 and round(V["n_pass_if_equal"], -3) == 97_000
assert V["day1_clearly_worse"] == "not clearly worse" and V["day1_high"] > 0   # day 1 is "not clear"
assert V["explore_same_mix_low"] < -0.5                                      # "still fails with the same mix"
