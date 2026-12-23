"""
Static charts for the landing page, slides and memo. Style comes only from design/tokens.json.

Run from the project folder:    python charts.py      (after analysis.py and build_design.py)
Reads : data/processed/key_numbers.json, data/processed/reached.csv
Writes: figures/slides/*.svg   for the 1280 x 720 slides (text at 16pt or more)
        figures/memo/*.svg     for the memo and its PDF (text at 8.5pt)
        figures/web/*.svg      the landing page's curve
        figures/phone/*.svg    the memo's and landing page's charts redrawn for a narrow screen
Teal is gate 30 and amber is gate 40, always. What belongs to neither is dark or grey.
Titles and source lines are real text on the page, not part of the picture.
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.text as mtext
import numpy as np
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as Shape

from _numbers import V, n

ROOT = Path(__file__).resolve().parent
GEN, FIG = ROOT / "design" / "generated", ROOT / "figures"
for f in (GEN / "static").glob("*.ttf"):
    font_manager.fontManager.addfont(f)
plt.style.use(GEN / "chart.mplstyle")
T = json.loads((ROOT / "design" / "tokens.json").read_text())
C = json.loads((GEN / "colours.json").read_text())
HEAD = dict(family=T["font"]["headline"], fontweight="semibold")
STRONG = dict(fontweight="semibold")
QUIET = dict(color=C["text_2"])
S, P = T["slide_pt"], T["print_pt"]
#            width in inches, label size, then the larger sizes
KINDS = {"slides": (12.33, S["label"], S["body"], S["name"], S["display"]),
         "memo": (6.77, T["chart_pt"]["memo"], P["body"], P["heading"], P["display"]),
         "web": (12.67, T["chart_pt"]["label"], T["web_px"]["body"] * 0.75, T["web_px"]["heading"] * 0.75, T["web_px"]["display"] * 0.75),
         "phone": (3.73, T["chart_pt"]["label"], 12, 16, T["web_px_phone"]["display"] * 0.75)}
PROBLEMS = []


def canvas(kind, height):
    """One plain drawing area over the whole chart, measured in ems (1 em = the label size)."""
    width, pt, *_ = KINDS[kind]
    fig = plt.figure(figsize=(width, height * pt / 72))
    ax = fig.add_axes([0, 0, 1, 1])
    w = width * 72 / pt
    ax.set_xlim(0, w); ax.set_ylim(height, 0); ax.axis("off")
    return fig, ax, w, KINDS[kind][1:]


def save(fig, kind, file):
    """Stop the build if two labels overlap or one runs off the edge."""
    r = fig.canvas.get_renderer(); fig.draw_without_rendering()
    boxes = [(t.get_text(), t.get_window_extent(r)) for t in fig.findobj(mtext.Text) if t.get_text().strip()]
    for i, (a, x) in enumerate(boxes):
        if min(x.x0, fig.bbox.x1 - x.x1, x.y0, fig.bbox.y1 - x.y1) < -2:
            PROBLEMS.append(f"{kind}/{file}: '{a}' runs off the edge")
        for b, y in boxes[i + 1:]:
            over = min(x.x1, y.x1) - max(x.x0, y.x0), min(x.y1, y.y1) - max(x.y0, y.y0)
            if over[0] > 1 and over[1] > 0.25 * min(x.height, y.height):
                PROBLEMS.append(f"{kind}/{file}: '{a}' overlaps '{b}'")
    (FIG / kind).mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / kind / file, metadata={"Date": None})
    plt.close(fig)
    print(f"figures/{kind}/{file}  {(FIG / kind / file).stat().st_size / 1024:.0f} KB")


def stripes(ax, patch, colour=None):
    """The HDB project's fine diagonal stripes, clipped to a shape. Sizes in CSS pixels, so charts and pages match."""
    period, line = T["layout"]["stripe_px"], T["layout"]["stripe_line_px"]
    inch = ax.figure.dpi_scale_trans
    box = patch.get_path().get_extents(patch.get_patch_transform() + ax.transData + inch.inverted())
    step, tall = period / 96 * 2 ** 0.5, box.height
    x = np.arange(np.floor((box.x0 - tall) / step) * step, box.x1 + step, step)
    lines = LineCollection([[(a, box.y0), (a + tall, box.y1)] for a in x], colors=colour or C["gate40_line"], linewidths=line * 0.75,
                           transform=inch, zorder=patch.get_zorder())
    ax.add_collection(lines, autolim=False)
    lines.set_clip_path(patch)


def runs(ax, x, y, parts, ha="left"):
    """Words of different colours and sizes on one baseline."""
    r = ax.figure.canvas.get_renderer()
    made, at = [], x
    for text, style in parts:
        t = ax.text(at, y, text, va="baseline", **style)
        at = ax.transData.inverted().transform((t.get_window_extent(r).x1, 0))[0]
        made.append(t)
    if ha != "left":
        shift = (at - x) * (0.5 if ha == "center" else 1)
        for t in made:
            t.set_x(t.get_position()[0] - shift)
    return at


def squares(ax, spots, side, colour, tall=None):
    """Many small squares as one shape (keeps the file small)."""
    v, tall = [], tall or side
    for a, b in spots:
        v += [(a, b), (a + side, b), (a + side, b + tall), (a, b + tall), (a, b)]
    codes = [Shape.MOVETO, Shape.LINETO, Shape.LINETO, Shape.LINETO, Shape.CLOSEPOLY] * len(spots)
    return ax.add_patch(PathPatch(Shape(v, codes), fc=colour, ec="none", lw=0))


def paths(kind):
    """Slide 1: the levels as stepping stones. Only the place of the first gate differs."""
    fig, ax, w, (pt, body, name, big) = canvas(kind, 17.7)
    pitch = w / 51.2
    x = lambda level: (level - 0.5) * pitch + (1.2 * pitch if level > 0 else 0)
    dot = 0.62 * pitch * pt * 0.98
    for y, gate, colour, key in ((5.3, 30, C["gate30"], "players_30"), (13.3, 40, C["gate40"], "players_40")):
        at = lambda level: (level - 0.5) * pitch + (pitch * 1.2 if level > gate else 0)     # the gate takes the room of one stone
        ax.plot([at(k) for k in range(1, gate + 1)], [y] * gate, "o", ms=dot, color=colour, mec="none")
        ax.plot([at(k) for k in range(gate + 1, 51)], [y] * (50 - gate), "o", ms=dot, color=C["chance"], mec="none")
        g = gate * pitch + pitch * 0.6
        ax.add_patch(Rectangle((g - 0.36, y - 1.75), 0.72, 3.5, fc=colour, ec="none"))
        runs(ax, 0, y - 2.1, [(f"First gate at level {gate}", dict(fontsize=body, color=C["text"], **STRONG)),
                              (f"   {n(key)} players", dict(fontsize=pt, **QUIET))])
        ax.text(g, y - 2.1, str(gate), ha="center", va="baseline", fontsize=big, color=colour, **HEAD)
    y = 13.3                                                          # the ten extra levels
    a, b = 30 * pitch + 0.1, 40 * pitch - 0.1
    ax.plot([a, a, b, b], [y + 1.3, y + 1.8, y + 1.8, y + 1.3], color=C["text"], lw=1.2)
    ax.text((a + b) / 2, y + 3.1, "10 more levels first", ha="center", va="center", fontsize=pt)
    ax.text(0, y + 3.1, "Level 1", va="center", fontsize=pt, **QUIET)
    ax.text(w, y + 3.1, "Level 50", ha="right", va="center", fontsize=pt, **QUIET)
    save(fig, kind, "01_paths.svg")


CURVE = [{k: (v if k == "gate_40_is" else float(v)) for k, v in row.items()} for row in csv.DictReader((ROOT / "data/processed/reached.csv").open())]


def far(kind, tall, zero, scale, last=160):
    """Slide 2: gate 40's lead, by rounds. Strong stripes where the lead is clear, pale where it is too close to call."""
    fig, ax, w, (pt, body, name, big) = canvas(kind, tall)
    phone = kind == "phone"
    rows = [r for r in CURVE if r["rounds"] <= last]
    k = np.array([r["rounds"] for r in rows]); d, lo, hi = (np.array([r[c] for r in rows]) for c in ("change", "low", "high"))
    x = lambda v: 0.7 + (v - 20) / (last - 20) * (w - 1.4)
    y = lambda v: zero - np.asarray(v) * scale
    ax.fill_between(x(k), y(lo), y(hi), color=C["gate40"], alpha=0.13, lw=0, zorder=1)
    clear = (k >= V["far_ahead_from"]) & (k <= V["far_ahead_to"])
    edge = lambda m: [(x(k[m][0]), zero), *zip(x(k[m]), y(d[m])), (x(k[m][-1]), zero)]
    shape = ax.add_patch(plt.Polygon(edge(clear), closed=True, fc=C["gate40"], ec="none", zorder=2))
    stripes(ax, shape)
    ax.plot(x(k), y(d), color=C["gate40"], lw=2.6 if kind == "slides" else 1.8, solid_joinstyle="round", zorder=4)
    ax.plot([0, w], [zero] * 2, color=C["gate30"], lw=2.6 if kind == "slides" else 1.8, zorder=3, solid_capstyle="butt")
    size = 13 if kind == "slides" else 8
    for v in (30, 50, 150):
        ax.plot([x(v)], [y(V[f"far_{v}_change"])], "o", ms=size, color=C["gate40"], mec=C["background"] if kind in ("slides", "web") else "white", mew=2, zorder=6)
    label = dict(va="center", fontsize=body if not phone else pt, **STRONG)
    # the peak: one big number, then the two shares behind it
    top, px = y(V["far_50_high"]) - 0.7, x(50)
    first = f"+{n('far_50_extra').lstrip('+')}"
    end = runs(ax, px - (0 if not phone else 1.2), top, [(first, dict(fontsize=big, color=C["gate40"], **HEAD))])
    if phone:
        ax.text(end + 0.6, top - 0.95, "in every 100,", va="center", fontsize=pt, **STRONG)
        runs(ax, end + 0.6, top + 0.55, [("at 50 rounds", dict(fontsize=pt, **STRONG))])
    else:
        gap = 0.9
        runs(ax, end + gap, top - 1.35, [("more of every 100 still going at 50 rounds", dict(fontsize=body, **STRONG))])
        runs(ax, end + gap, top + 0.15, [(f"{V['far_50_40']:.1f}", dict(fontsize=body, color=C["gate40"], **STRONG)), (" with the later gate, ", dict(fontsize=pt, **QUIET)),
                                         (f"{V['far_50_30']:.1f}", dict(fontsize=body, color=C["gate30"], **STRONG)), (" with the earlier one", dict(fontsize=pt, **QUIET))])
    # the two ends of the story
    if phone:
        ax.text(x(150) + 1.2, y(V["far_150_high"]) - 1.2, "Too close\nto call", ha="right", va="bottom", fontsize=pt, linespacing=1.25, **STRONG)
    else:
        ax.text(0, y(V["far_30_high"]) - 1.3, "Level at 30", ha="left", **label)
        ax.text(x(150) + 1, y(V["far_150_high"]) - 1.3, "Too close to call", ha="right", **label)
    base = y(lo.min()) + 1.3
    for v in (20, 30, 50, 75, 100, 125, 150):
        if not (phone and v in (20, 75, 125)):
            ax.text(x(v), base, str(v), ha="center" if v > 20 else "left", va="center", fontsize=pt, **QUIET)
    ax.text(0, base + 1.75, "Rounds played in the first 14 days", va="center", fontsize=pt, **QUIET)
    ax.text(w, y(-0.95) if not phone else base + 1.75, "Teal line: same as gate 30" if not phone else "Teal: gate 30", ha="right", va="center", fontsize=pt, color=C["gate30"], **STRONG)
    save(fig, kind, "02_far.svg")


LESS, MOST = (round(V[f"explore_before_gate_{k}"] * 10) for k in ("least", "most"))   # points x 10 = players per 1,000
FEWER = round(V["day7_per_1000"])
assert (LESS, MOST, FEWER) == (4, 5, 8)                            # "about 4, a 5th that depends, and 3"


def missing(ax, left, y, side, gap, lw, count=FEWER):
    """The players who are back in the gate-30 grid but not in the gate-40 one: hollow amber squares."""
    return [ax.add_patch(Rectangle((left + i * (side + gap), y), side, side, fc=C["panel"], ec=C["gate40"], lw=lw, zorder=5))
            for i in range(count)]


def people(kind):
    """Slide 3: 1,000 players in each group, one square each. Five full rows of teal; the amber falls 8 squares short."""
    fig, ax, w, (pt, body, name, big) = canvas(kind, 21.0)
    thirty, forty = (round(V[f"day7_per_1000_{g}"]) for g in (30, 40))
    rows = 5
    cols = thirty // rows
    assert thirty == rows * cols and thirty - forty == FEWER        # the 8 end the last coloured row
    head, gutter, margin = 3.2, 2.6, 5.9
    half = (w - gutter - margin) / 2
    step = half / cols
    side, top = step * 0.8, head + 0.8
    for left, gate, back, colour in ((0, 30, thirty, C["gate30"]), (half + gutter, 40, forty, C["gate40"])):
        runs(ax, left, head, [(str(back), dict(fontsize=big, color=colour, **HEAD)), (f"  came back, gate at level {gate}", dict(fontsize=pt))])
        spot = lambda i: (left + (i % cols) * step, top + (i // cols) * step)
        squares(ax, [spot(i) for i in range(back)], side, colour)
        squares(ax, [spot(i) for i in range(thirty, 1000)], side, C["chance"])
    x, y = spot(forty)
    inset = side * 0.06                                              # keep each outline inside its own square
    missing(ax, x + inset, y + inset, side - 2 * inset, step - side + 2 * inset, 1.3)
    ax.plot([w - margin - (step - side) + 0.3, w - margin + 0.7], [y + side / 2] * 2, color=C["text"], lw=1.2)
    ax.text(w - margin + 1.0, y + side / 2, f"{FEWER} fewer", va="center", fontsize=body, **STRONG)
    save(fig, kind, "03_people.svg")


def short(kind, tall):
    """Memo page 1: the two totals, and the 8 squares between them."""
    fig, ax, w, (pt, body, name, big) = canvas(kind, tall)
    phone = kind == "phone"
    base = big / pt * 1.08 + (0.6 if phone else 0)
    third = w * (0.5 if phone else 0.3)
    for left, gate, colour in ((0, 30, C["gate30"]), (third, 40, C["gate40"])):
        end = runs(ax, left, base, [(n(f"day7_per_1000_{gate}"), dict(fontsize=big, color=colour, **HEAD))])
        ax.text(end + 0.6, base - 0.75, f"came back,\ngate at {gate}", va="center", fontsize=pt, linespacing=1.3)
    side, gap = 2.0, 0.5
    left, y = (0, base + 1.6) if phone else (w * 0.56, base - side + 0.05)
    missing(ax, left + 0.1, y, side, gap, 1.6)
    ax.text(left + FEWER * (side + gap) + 0.4, y + side / 2, f"{FEWER} fewer", va="center", fontsize=body if not phone else pt, **STRONG)
    save(fig, kind, "03_missing.svg")


def eight(kind, tall):
    """Slide 4 and memo page 2: the 8 squares again, sorted by what could explain them."""
    fig, ax, w, (pt, body, name, big) = canvas(kind, tall)
    phone = kind == "phone"
    size = {"slides": S["large"], "memo": pt, "phone": pt}[kind]
    gap, apart = {"slides": (0.5, 1.5), "memo": (0.8, 2.2), "phone": (0.5, 0.9)}[kind]
    side = 4.0 if kind == "memo" else (w - 5 * gap - 2 * apart - 0.2) / 8              # slides and phone: as large as the width allows
    x = lambda i: 0.1 + i * (side + gap) + (apart - gap) * ((i >= LESS) + (i >= MOST))
    line = size / pt * 1.35
    y = 0.2 if phone else size / pt * 1.35 + 0.9
    for i in range(FEWER):
        box = ax.add_patch(Rectangle((x(i), y), side, side, fc=C["text"] if i < LESS else C["panel"], ec=C["gate40"] if i >= MOST else C["text"],
                                     lw={"slides": 3, "memo": 1.6, "phone": 1.6}[kind], zorder=3))
        if LESS <= i < MOST:
            stripes(ax, box, C["text"])
    middle = lambda a, b: (x(a) + x(b) + side) / 2
    count = FEWER - MOST
    if phone:                                                       # no room beside each other: one line of words per group
        for k, (label, a) in enumerate(((f"About {LESS} may have nothing to do with the gate", 0), ("The striped one depends where I draw the line", LESS),
                                        (f"The gate could explain the other {count}", MOST))):
            ax.text(0, y + side + 1.5 + k * 1.6, label, va="center", fontsize=pt, **(STRONG if a == 0 else {}))
    else:
        below = y + side + 0.75 + line / 2
        ax.text(x(0), below, f"About {LESS} may have nothing to do with the gate", va="center", fontsize=size, **STRONG)
        ax.text(middle(LESS, LESS), y - 0.5 - line / 2, "Depends where I draw the line", ha="center", va="center", fontsize=size)
        ax.text(x(MOST), below, "The gate could explain these", va="center", fontsize=size, color=C["gate40"], **STRONG)
    save(fig, kind, "04_eight.svg")


def rule(kind, tall):
    """Slide 5 and memo page 2: gate 40's change on day 7 against gate 30 (teal) and my safety line (dashed). Hollow and dashed = what-if."""
    fig, ax, w, (pt, body, name, big) = canvas(kind, tall)
    phone, slide = kind == "phone", kind == "slides"
    size = body if slide else pt
    start = 0.5 if phone else 13.5 if slide else 11.5
    x = lambda v: start + (v + 1.45) / (1.85 if not phone else 1.75) * (w - start - 0.5)
    top, bottom = 2.4, tall - 0.3
    ax.add_patch(Rectangle((x(-1.45), top), x(-0.5) - x(-1.45), bottom - top, fc=C["chance"], ec="none", zorder=0))
    ax.plot([x(-0.5)] * 2, [top, bottom], color=C["text"], lw=1.5, ls=(0, (4, 3)), zorder=1)
    gap = top + (bottom - top) / 2 * (1.42 if not phone else 1.55) + (1.9 if slide else 1.6)      # the teal line stops around the "+0.01" label
    for a, b in ((top, gap - size * 0.055), (gap + size * 0.055, bottom)):
        ax.plot([x(0)] * 2, [a, b], color=C["gate30"], lw=2.6 if slide else 1.8, solid_capstyle="butt", zorder=1)
    ax.text(x(-1.45), 1.2, "Too big a loss" if not phone else "Too big", va="center", fontsize=pt, **QUIET)
    ax.text(x(-0.5), 1.2, "My safety line, −0.5" if not phone else "My line, −0.5", ha="center", va="center", fontsize=pt)
    ax.text(x(0), 1.2, "Same as gate 30" if not phone else "Gate 30", ha="center", va="center", fontsize=pt, color=C["gate30"], **STRONG)
    each = (bottom - top) / 2
    for k, (key, label, real) in enumerate((("day7", "Real data", True), ("harsh", "Harshest check", False))):
        y = top + each * (k + (0.42 if not phone else 0.55))
        lo, mid, hi = (x(V[f"{key}_{e}"]) for e in ("low", "change", "high"))
        if phone:
            ax.text(x(-1.45) + 0.4, y - 1.7, label + ("" if real else ", a what-if"), va="center", fontsize=pt, **STRONG)
        else:
            ax.text(0, y - (0 if real else 0.05), label, va="center", fontsize=size, **STRONG)
            if not real:
                ax.text(0, y + size / pt * 1.3, "a what-if", va="center", fontsize=pt, **QUIET)
        ax.plot([lo, hi], [y, y], color=C["gate40"], lw=7 if slide else 4, solid_capstyle="butt", dash_capstyle="butt", ls="-" if real else (0, (1.6, 0.7)), zorder=3)
        ax.plot([mid], [y], "o", ms=20 if slide else 10, color=C["gate40"] if real else C["panel"], mec=C["panel"] if real else C["gate40"], mew=3 if slide else 1.8, zorder=4)
        drop = 1.9 if slide else 1.6
        ax.text(lo, y + drop, n(f"{key}_low"), ha="center", va="center", fontsize=size, color=C["gate40"], zorder=5, **STRONG)
        ax.text(hi, y + drop, n(f"{key}_high"), ha="center", va="center", fontsize=size, color=C["gate40"], zorder=5, **STRONG)
    save(fig, kind, "05_rule.svg")


paths("slides")
far("slides", 21.9, 14.0, 2.75)
people("slides")
eight("slides", 12.7)
rule("slides", 17.7)
far("memo", 15.0, 9.1, 1.5)
short("memo", 4.2)
eight("memo", 8.8)
rule("memo", 11.6)
far("web", 19.5, 12.4, 2.3)
far("phone", 18.6, 11.6, 2.0)
short("phone", 7.2)
eight("phone", 8.8)
rule("phone", 14.5)
assert not PROBLEMS, "\n".join(PROBLEMS)
