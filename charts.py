"""
Static charts for the slides and memo. Style comes only from design/tokens.json.

Run from the project folder:    python charts.py      (after analysis.py and build_design.py)
Reads : data/processed/key_numbers.json
Writes: figures/slides/*.svg   for the 1280 x 720 slides (text at 16pt or more)
        figures/memo/*.svg     for the memo and its PDF (text at 8.5pt)
        figures/web/*.svg, figures/phone/*.svg   the landing page's one chart, at two widths
Titles and source lines are real text on the page, not part of the picture.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.text as mtext
import numpy as np
from matplotlib import font_manager

from _numbers import V, n, rng

ROOT = Path(__file__).resolve().parent
GEN, FIG = ROOT / "design" / "generated", ROOT / "figures"
for f in (GEN / "static").glob("*.ttf"):
    font_manager.fontManager.addfont(f)
plt.style.use(GEN / "chart.mplstyle")
T = json.loads((ROOT / "design" / "tokens.json").read_text())
C = json.loads((GEN / "colours.json").read_text())
HEAD = dict(family=T["font"]["headline"], fontweight="semibold")
STRONG = dict(fontweight="semibold")
PROBLEMS = []


def canvas(width, height, pt):
    """One plain drawing area over the whole chart, measured in ems (1 em = the label size)."""
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    w, h = width * 72 / pt, height * 72 / pt
    ax.set_xlim(0, w); ax.set_ylim(h, 0); ax.axis("off")
    return fig, ax, w, h


def save(fig, kind, file):
    """Stop the build if two labels overlap or one runs off the edge."""
    r = fig.canvas.get_renderer(); fig.draw_without_rendering()
    boxes = [(t.get_text(), t.get_window_extent(r)) for t in fig.findobj(mtext.Text) if t.get_text().strip()]
    for i, (a, x) in enumerate(boxes):
        if min(x.x0, fig.bbox.x1 - x.x1, x.y0, fig.bbox.y1 - x.y1) < -2:
            PROBLEMS.append(f"{file}: '{a}' runs off the edge")
        for b, y in boxes[i + 1:]:
            over = min(x.x1, y.x1) - max(x.x0, y.x0), min(x.y1, y.y1) - max(x.y0, y.y0)
            if over[0] > 1 and over[1] > 0.25 * min(x.height, y.height):
                PROBLEMS.append(f"{file}: '{a}' overlaps '{b}'")
    (FIG / kind).mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / kind / file, metadata={"Date": None})
    plt.close(fig)
    print(f"figures/{kind}/{file}")


def slide_change():
    """Slide 3: the day-7 change and its range. One mark, one line, one reference."""
    pt = T["slide_pt"]["label"]
    fig, ax, w, h = canvas(12.33, 4.6, pt)
    x = lambda v: 1.5 + (v + 1.6) / 2.1 * (w - 3)                # -1.6 to +0.5 points
    y, axis = 9.4, 16.4
    ax.plot([x(0)] * 2, [3.2, axis], color=C["text"], lw=1.5)
    ax.text(x(0), 2.3, "No change", ha="center", va="center", fontsize=pt)
    lo, mid, hi = (x(V[f"day7_{k}"]) for k in ("low", "change", "high"))
    ax.plot([lo, hi], [y, y], color=C["text"], lw=7, solid_capstyle="butt")
    ax.plot([mid], [y], "o", ms=26, color=C["text"], mec=C["background"], mew=3)
    ax.text(mid, y - 4.2, f"{n('day7_change')} points", ha="center", va="center", fontsize=T["slide_pt"]["display"], **HEAD)
    for px, k in ((lo, "low"), (hi, "high")):
        ax.text(px, y + 1.9, n(f"day7_{k}"), ha="center", va="center", fontsize=T["slide_pt"]["body"], **STRONG)
    ax.text(mid, y + 4.3, "True changes in this range fit the data reasonably well (95% interval)", ha="center", va="center",
            fontsize=pt, color=C["text_2"])
    ax.plot([x(-1.6), x(0.5)], [axis, axis], color=C["line"], lw=1)
    for v in (-1.5, -1, -0.5, 0, 0.5):
        ax.plot([x(v)] * 2, [axis, axis + 0.35], color=C["line"], lw=1)
        ax.text(x(v), axis + 1.3, "0" if v == 0 else f"{v:+.1f}".replace("-", "−"), ha="center", va="center", fontsize=pt, color=C["text_2"])
    ax.text(x(-1.6), axis + 3.3, "← Gate-40 group came back less, in percentage points", va="center", fontsize=pt, color=C["text_2"])
    ax.text(x(0.5), axis + 3.3, "More →", ha="right", va="center", fontsize=pt, color=C["text_2"])
    save(fig, "slides", "03_change.svg")


def small_change(kind, width, height, pt, big):
    """Landing page: the same picture as slide 3, for a wide screen and for a phone."""
    fig, ax, w, h = canvas(width, height, pt)
    x = lambda v: 1.2 + (v + 1.55) / 1.85 * (w - 2.4)
    y, end = h - 3.4, h - 0.3
    ax.plot([x(0)] * 2, [2.2, end], color=C["text"], lw=1.5)
    ax.text(x(0), 1.2, "No change", ha="center", va="center", fontsize=pt)
    lo, mid, hi = (x(V[f"day7_{k}"]) for k in ("low", "change", "high"))
    ax.plot([lo, hi], [y, y], color=C["text"], lw=5, solid_capstyle="butt")
    ax.plot([mid], [y], "o", ms=15, color=C["text"], mec=C["background"], mew=2.5)
    ax.text(mid, y - 1.1 - big / pt * 0.75, f"{n('day7_change')} points", ha="center", va="center", fontsize=big, **HEAD)
    for px, k in ((lo, "low"), (hi, "high")):
        ax.text(px, y + 1.7, n(f"day7_{k}"), ha="center", va="center", fontsize=pt)
    save(fig, kind, "change.svg")


def slide_answer():
    """Slide 1: 1,000 installs as squares. The 8 that make the difference are dark."""
    pt = T["slide_pt"]["label"]
    fig, ax, w, h = canvas(12.33, 4.75, pt)
    both, extra = round(V["day7_per_1000_40"]), round(V["day7_per_1000"])
    ax.text(0, 5.6, str(extra), va="center", fontsize=T["slide_pt"]["hero"], **HEAD)
    ax.text(4.4, 5.9, "fewer returning\nplayers per\n1,000 installs", va="center", fontsize=T["slide_pt"]["body"], linespacing=1.35, **STRONG)
    left, top, step, side = 18.2, 1.0, 0.54, 0.41               # 50 across, 20 down, filled row by row
    for i in range(1000):
        row, col = divmod(i, 50)
        colour = C["chance_core"] if i < both else C["text"] if i < both + extra else C["chance"]
        ax.add_patch(plt.Rectangle((left + col * step, top + row * step * 1.5), side, side * 1.5, color=colour, lw=0))
    words, y = left + 50 * step + 0.6, lambda row: top + (row + 0.4) * step * 1.5
    ax.text(words, y(1), f"{both} came back in\nthe gate-40 group", va="center", fontsize=pt, color=C["text_2"], linespacing=1.3)
    ax.text(words, y(5.2), f"+{extra} more in the\ngate-30 group", va="center", fontsize=pt, linespacing=1.3, **STRONG)
    ax.text(words, y(12), "Did not come back", va="center", fontsize=pt, color=C["text_2"])
    ax.text(words, y(18.5), "Each square is\none install", va="center", fontsize=pt, color=C["text_2"], linespacing=1.3)
    save(fig, "slides", "01_answer.svg")


def slide_groups():
    """Slide 2: two paths through the levels. Only the place of the first gate differs."""
    pt, body = T["slide_pt"]["label"], T["slide_pt"]["body"]
    fig, ax, w, h = canvas(12.33, 4.6, pt)
    x = lambda level: 14.5 + (level - 1) / 49 * (w - 16.5)
    for y, gate, colour, key, note in ((5.6, 30, C["gate30"], "players_30", "The existing gate"), (13.6, 40, C["gate40"], "players_40", "The change tested")):
        ax.text(0, y - 0.9, f"Gate {gate}", va="center", fontsize=T["slide_pt"]["name"], **HEAD)
        ax.text(0, y + 1.1, f"{n(key)} players", va="center", fontsize=pt)
        ax.plot([x(1), x(gate)], [y, y], color=colour, lw=9, solid_capstyle="butt")
        ax.plot([x(gate), x(50)], [y, y], color=C["chance_core"], lw=3, solid_capstyle="butt")
        ax.plot([x(gate)] * 2, [y - 1.7, y + 1.7], color=colour, lw=9, solid_capstyle="butt")
        ax.text(x(gate), y - 3.0, f"First gate: level {gate}", ha="center", va="center", fontsize=body, **STRONG)
        ax.text(x(1), y + 1.6, note, va="center", fontsize=pt, color=C["text_2"])
    ax.text(x(1), 18.9, "Level 1", va="center", fontsize=pt, color=C["text_2"])
    ax.text(x(50), 18.9, "Level 50", ha="right", va="center", fontsize=pt, color=C["text_2"])
    save(fig, "slides", "02_groups.svg")


def slide_rule():
    """Slide 5: both ranges reach into the zone beyond our limit."""
    pt, body = T["slide_pt"]["label"], T["slide_pt"]["body"]
    fig, ax, w, h = canvas(12.33, 4.3, pt)
    x = lambda v: 13.5 + (v + 1.45) / 1.75 * (w - 15)
    top, bottom = 2.6, 17.2
    ax.add_patch(plt.Rectangle((x(-1.45), top), x(-0.5) - x(-1.45), bottom - top, color=C["chance"], lw=0))
    ax.plot([x(-0.5)] * 2, [top, bottom], color=C["text_2"], lw=1.5, ls=(0, (4, 3)))
    ax.plot([x(0)] * 2, [top, bottom], color=C["text"], lw=1.5)
    ax.text(x(-1.45), 1.4, "Too big a loss", va="center", fontsize=pt, color=C["text_2"])
    ax.text(x(-0.5), 1.4, "Our limit, −0.5", ha="center", va="center", fontsize=pt)
    ax.text(x(0), 1.4, "No change", ha="center", va="center", fontsize=pt)
    for y, key, label, real in ((6.2, "day7", "Real data", True), (12.6, "harsh", "Harshest check\n(what-if)", False)):
        lo, mid, hi = (x(V[f"{key}_{k}"]) for k in ("low", "change", "high"))
        ax.text(0, y, label, va="center", fontsize=body, linespacing=1.3, **STRONG)
        ax.plot([lo, hi], [y, y], color=C["text"], lw=7, solid_capstyle="butt")
        ax.plot([mid], [y], "o", ms=20, color=C["text"] if real else C["background"], mec=C["background"] if real else C["text"], mew=3)
        ax.text(lo, y + 1.8, n(f"{key}_low"), ha="center", va="center", fontsize=body, **STRONG)
        ax.text(hi, y + 1.8, n(f"{key}_high"), ha="center", va="center", fontsize=body, bbox=dict(facecolor=C["background"], edgecolor="none", pad=1))
    save(fig, "slides", "05_rule.svg")


def memo_bands():
    """Memo page 2: where the 789 players are, by rounds played."""
    pt = T["chart_pt"]["memo"]
    fig, ax, w, h = canvas(2.3, 1.45, pt)
    rows = (("0 rounds", "band_0_gap"), ("1 to 9", "band_1_9_gap"), ("10 to 29", "band_10_29_gap"), ("30 or more", "band_30_up_gap"))
    x = lambda v: 7.6 + (v + 45) / 495 * (w - 11.2)
    for i, (label, key) in enumerate(rows):
        y = 1.6 + i * 2.9
        ax.text(0, y, label, va="center", fontsize=pt)
        ax.add_patch(plt.Rectangle((min(x(0), x(V[key])), y - 0.75), abs(x(V[key]) - x(0)), 1.5, color=C["warning"], lw=0))
        ax.text(max(x(0), x(V[key])) + 0.5, y, n(key), va="center", fontsize=pt, **STRONG)
    ax.plot([x(0)] * 2, [0.4, h - 0.6], color=C["text_2"], lw=0.8)
    save(fig, "memo", "02_bands.svg")


def slide_split():
    """Slide 4: the 789-player gap against the gaps chance alone would give in a 50/50 split."""
    pt = T["slide_pt"]["label"]
    fig, ax, w, h = canvas(12.33, 4.2, pt)
    x = lambda v: 1.5 + (v + 1100) / 2350 * (w - 3)
    base, tall = 15.0, 11.0
    sd = math.sqrt(V["players_total"])
    usual = V["split_usual_gap"]
    v = np.linspace(-1100, 1250, 600)
    curve = lambda v: base - tall * np.exp(-(v / sd) ** 2 / 2)
    ax.fill_between(x(v), curve(v), base, color=C["chance"], lw=0)
    u = np.linspace(-usual, usual, 300)
    ax.fill_between(x(u), curve(u), base, color=C["chance_core"], lw=0)
    ax.plot([x(-1100), x(1250)], [base, base], color=C["line"], lw=1)
    ax.text(x(0), base - 4.6, "Chance alone usually\nkeeps the gap in here", ha="center", va="center", fontsize=pt, linespacing=1.4)
    for t, s in ((-usual, "−590"), (0, "0"), (usual, "590")):
        ax.text(x(t), base + 1.2, s, ha="center", va="center", fontsize=pt, color=C["text_2"])
    g = x(V["gap"])
    ax.plot([g, g], [5.4, base], color=C["warning"], lw=5, solid_capstyle="butt")
    ax.text(g, 2.6, n("gap"), ha="center", va="center", fontsize=T["slide_pt"]["display"], color=C["warning"], **HEAD)
    ax.text(x(-1100), base + 3.0, "Gap between groups, in players", va="center", fontsize=pt, color=C["text_2"])
    assert round(usual, -1) == 590
    save(fig, "slides", "04_split.svg")


def memo_change():
    """Memo page 1: the real result and the harshest case, against zero and our limit."""
    pt = T["chart_pt"]["memo"]
    fig, ax, w, h = canvas(2.3, 2.55, pt)
    x = lambda v: 0.6 + (v + 1.42) / 1.6 * (w - 1.2)
    top, bottom = 2.9, h - 0.4
    ax.plot([x(0)] * 2, [top, bottom], color=C["text"], lw=1)
    ax.plot([x(-0.5)] * 2, [top, bottom], color=C["text_2"], lw=0.9, ls=(0, (3, 2.5)))
    ax.text(x(0), 1.4, "No\nchange", ha="center", va="center", fontsize=pt, linespacing=1.2)
    ax.text(x(-0.5), 1.4, "Our limit\n−0.5", ha="center", va="center", fontsize=pt, linespacing=1.2, color=C["text_2"])
    for y, key, label, real in ((7.6, "day7", "Real data", True), (15.2, "harsh", "Harshest case", False)):
        lo, mid, hi = (x(V[f"{key}_{k}"]) for k in ("low", "change", "high"))
        box = dict(facecolor="white", edgecolor="none", pad=1.2)
        ax.text(x(-1.42), y - 2.6, label, va="center", fontsize=pt, bbox=box, zorder=3, **(STRONG if real else {}))
        ax.plot([lo, hi], [y, y], color=C["text"], lw=3.2 if real else 1.4, solid_capstyle="butt", zorder=4)
        ax.plot([mid], [y], "o", ms=8, color=C["text"] if real else "white", mec=C["text"], mew=1.4, zorder=5)
        ax.text(mid, y + 1.6, n(f"{key}_change"), ha="center", va="center", fontsize=pt, bbox=box, zorder=3, **(STRONG if real else {}))
    save(fig, "memo", "01_change.svg")


slide_answer(); slide_groups(); slide_change(); slide_split(); slide_rule()
memo_change(); memo_bands()
small_change("web", 12.67, 2.35, T["web_px"]["small"] * 0.75, T["web_px"]["display"] * 0.75)
small_change("phone", 3.73, 1.9, T["chart_pt"]["label"], T["web_px_phone"]["display"] * 0.75)
assert not PROBLEMS, "\n".join(PROBLEMS)
