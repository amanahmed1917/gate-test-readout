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
    return (f'<figure><figcaption>{sub}</figcaption><img src="figures/memo/{file}" alt="{escape(alt)}">'
            f'<p class="source">{escape(source)}</p></figure>')


def table(head, rows, bold=()):
    """First column = row name. Rows listed in `bold` are emphasised."""
    cells = lambda r: "".join(f"<td>{c}</td>" for c in r[1:])
    body = "".join(f'<tr{" class=\"example\"" if i in bold else ""}><th>{r[0]}</th>{cells(r)}</tr>' for i, r in enumerate(rows))
    return f'<table class="grid"><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{body}</tbody></table>'


SCENARIOS = (("Real data", "day7"), ("Harshest case", "harsh"), ("Mirror case", "mirror"))
LIMITS = ("0.25", "0.5", "1.0")


def verdicts():
    """Does gate 40 pass, at three limits? Judged on unrounded numbers in analysis.py."""
    word = {"pass": "just passes", "fail": "fails"}
    cell = lambda key, m: "just fails" if (key, m) == ("mirror", "1.0") else word[V[f"{key}_verdict_{m}"]]
    return table(("Limit, points", *LIMITS), [(label, *(cell(key, m) for m in LIMITS)) for label, key in SCENARIOS])


def before_gate():
    cuts = (20, 25, 30, 35)
    line = lambda label, part: (label, *(n(f"explore_{c}_{part}") for c in cuts))
    return table(("Light means fewer rounds than", *map(str, cuts)),
                 [line("Different share of light players", "mix"), line("Light players came back less", "light"),
                  line("<b>May predate the gate</b> (sum of the two)", "before_gate"), line("Heavier players came back less", "heavy")], bold=(2,))


def measures():
    row = lambda label, k: (label, n(f"{k}_change"), rng(k), n(f"{k}_p"), n(f"{k}_p_holm"))
    return table(("", "Change", "95% interval", "p", "p, adjusted"), [row("Day 7", "day7"), row("Day 1", "day1")])


def methods():
    row = lambda label, m: (label, rng(f"day7{m}"), rng(f"harsh{m}"))
    return table(("95% interval, day 7", "Real data", "Harshest case"),
                 [row("z-test", ""), row("Bootstrap", "_bootstrap"), row("Bayesian", "_bayesian")])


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
assert V["harsh_verdict_1.0"] == "pass" and V["mirror_verdict_1.0"] == "fail"  # "just passes", "just fails"
assert abs(V["harsh_low"] + 1) < 0.02 and abs(V["mirror_low"] + 1) < 0.02
assert V["break_clearly_worse"] < V["gap"] < V["break_rule"]
assert V["returners_restoring_clearly_worse"] <= 8                           # "if just 8 of the 789 had come back"
assert V["light_clearly_worse"] == "clearly worse"
assert V["split_p"] < 0.01 and V["split_p"] > 0.0005                         # the two cut-offs disagree
assert round(V["n_detect_half_point"], -3) == 96_000 and round(V["n_pass_if_equal"], -3) == 97_000
assert V["day1_clearly_worse"] == "not clearly worse" and V["day1_high"] > 0   # day 1 is "not clear"
assert V["explore_same_mix_low"] < -0.5                                      # "still fails with the same mix"
