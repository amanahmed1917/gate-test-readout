"""Check all four pieces against data/processed/key_numbers.json. build.sh runs this last.

1. Source: figures typed by hand in the .qmd files and README are only settings (SETTINGS) or tied to a key number (TYPED).
2. Pages: every number on every page, and in every chart's description, is a key number or a setting.
3. One story: the headline figures and the main doubt appear in every piece.
4. Wording: nothing implies we ran the test, that the gate caused the whole drop, or that anything is proven.
5. PDFs: page counts, and nothing from this computer inside.
6. Privacy: no personal path, e-mail, phone number, key or userid in anything that ships; the raw file stays out.
"""
import csv
import html
import json
import re
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
K = json.loads((ROOT / "data/processed/key_numbers.json").read_text())
V = {k: d["value"] for k, d in K.items()}
SHOW = {d["show"].lstrip("+-") for d in K.values()}

# Digits that are not results: names, dates, settings of the method
FIXED = [r"23 December 2026", r"14 September 2020", r"[Gg]ates?[ \u2011-](?:30|40)\b", r"levels? (?:30|40|1|50)\b", r"level 30 or level 40", r"[Dd]ay[ \u2011-][17]\b", r"\b7 days", r"\b1 day\b", r"14 days",
         r"\b95%", r"\b50/50\b", r"1,000 installs", r"(?:per|of) 1,000", r"\b0\.5[ -]points?", r"[Ll]imit(?: is a loss)?(?:,| of)? (?:minus |−)?0\.5", r"(?:rule|loss) (?:at|of) 0\.5(?: points)?", r"our 0\.5 (?:limit|rule)",
         r"[Aa]t 1\.0", r"at 0\.25 and 0\.5", r"0\.25 0\.5 1\.0", r"0\.25, 0\.5 (?:and|or) 1\.0", r"20 25 30 35", r"At 35 rounds", r"30[ -]round(?: line|s)", r"(?<![\d,])0 rounds|1 to 9|10 to 29|30 or more", r"cut-off of 0\.01", r"0\.0005", r"80% (?:power|chance)",
         r"\b[1-5] minutes?", r"Source Serif 4", r"Python 3\.14", r"Quarto\S* 1\.\d+", r"\b1\.1\b", r"(?m)^\d\. ", r"0 to (?:3,000|100)", r"A/B"]
# Rounded or typed by hand in prose and chart descriptions, each tied to its key number
TYPED = {"590": round(V["split_usual_gap"], -1), "97,000": round(V["n_pass_if_equal"], -3), "96,000": round(V["n_detect_half_point"], -3),
         "50,000": round(V["most_rounds"], -3), "8": round(V["day7_per_1000"]), "4": round(V["light_rate"]),
         "19": round(100 * (V["day7_returned_30"] + V["day7_returned_40"]) / V["players_total"])}
for text, value in TYPED.items():
    assert float(text.replace(",", "")) == value, f"typed figure {text} no longer matches {value}"
ALLOWED = SHOW | set(TYPED) | {f"{abs(v):,.2f}" for v in V.values() if isinstance(v, float)}
numbers = lambda text: [t.rstrip(",.") for t in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]


def strip_fixed(text):
    for pattern in FIXED:
        text = re.sub(pattern, " ", text)
    return text


# --- 1 and 2. every figure
for name in ("index.qmd", "slides.qmd", "memo.qmd"):
    text = re.sub(r"\A---\n.*?\n---\n", "", (ROOT / name).read_text(), flags=re.S)
    text = re.sub(r"```\{python\}.*?```|`\{python\}[^`]*`|\]\([^)]*\)|<[^>]+>|\{[^}]*\}", " ", text, flags=re.S)
    typed = [x for x in numbers(strip_fixed(text)) if x not in TYPED]
    assert not typed, f"{name}: figures typed by hand: {typed}"


def page_text(name):
    page = (SITE / name).read_text()
    page = page[page.index("<body"):]
    page = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page, flags=re.S)
    page = re.sub(r'<img\b[^>]*?\balt="([^"]*)"[^>]*>', r" \1 ", page)      # a chart's words are drawn as shapes, so read its description
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


PAGES = ("index.html", "slides.html", "memo.html", "tryit.html")
TEXT = {n: page_text(n) for n in PAGES}
TEXT["README.md"] = " ".join(re.sub(r"```.*?```|`[^`]*`|\]\([^)]*\)", " ", re.sub(r"(?m)^\d\. ", "", (ROOT / "README.md").read_text()), flags=re.S).split())
for name, text in TEXT.items():
    found = numbers(strip_fixed(re.sub(r"(?<!\S)\d\. (?=[A-Z])", " ", text)))
    unknown = sorted(set(found) - ALLOWED)
    assert not unknown, f"{name}: numbers not in key_numbers.json: {unknown}"
    print(f"{name}: all {len(found)} figures match key_numbers.json")

# --- 3. one story
for name in ("index.html", "slides.html", "memo.html", "README.md"):
    for want in ("0.82", "1.33", "0.31", K["gap"]["show"], "8 fewer", "50/50", "came back less", "independent readout of a public practice dataset"):
        assert want in TEXT[name], f"{name}: '{want}' is missing"
    assert re.search(r"before the gate|predate the gate", TEXT[name]), f"{name}: the main doubt is missing"
    assert "About half" in TEXT[name] or "about half" in TEXT[name], f"{name}: 'about half' is missing"
assert "may have been there before the gate" in TEXT["tryit.html"] and 'href="memo.html#the-main-doubt"' in (SITE / "tryit.html").read_text()
assert 'id="the-main-doubt"' in (SITE / "memo.html").read_text()
for name in ("slides.html", "memo.html", "README.md"):
    for want in (K["explore_before_gate_least"]["show"], K["explore_before_gate_most"]["show"], K["break_rule"]["show"], "already public when we chose this rule"):
        assert want in TEXT[name], f"{name}: '{want}' is missing"
counts = json.loads(re.search(r'id="counts">(\{.*?\})<', (SITE / "tryit.html").read_text()).group(1))
assert counts == {"n30": V["players_30"], "x30": V["day7_returned_30"], "n40": V["players_40"], "x40": V["day7_returned_40"], "gap": V["gap"], "limit": 0.5}
print("the headline figures, the main doubt and 'independent readout' are in every piece")

# --- 4. wording
BANNED = [r"\bproven\b", r"\bproves?\b", r"pre-?registered", r"no difference", r"no effect", r"95% (?:chance|probability|likely)", r"observed power",
          r"\bwe (?:ran|run|tested|split|assigned|launched|collected|logged|randomi[sz]ed)\b", r"\bour (?:test|experiment|game|players|users|studio|company|team|app)\b", r"\bI (?:ran|tested)\b",
          r"evidence of harm is", r"gate (?:40 )?(?:made|caused|cost|lost|drove)\b"]
said = dict(TEXT) | {f: (ROOT / f).read_text() for f in ("gate_logic.js", "tryit_view.js", "charts.py", "data/SOURCES.md", "notes/split_patterns.md")}
for name, text in said.items():
    text = text.replace("does not show that the gate caused the whole drop", "")          # the one allowed use
    for pattern in BANNED:
        hit = re.search(pattern, text)
        assert not hit, f"{name}: banned wording '{hit.group(0)}'"
for name in ("README.md", "data/SOURCES.md"):
    source = (ROOT / name).read_text()
    for want in ('Kaggle lists the licence as "Other (specified in description)". We treat the raw file as not shareable, so it is not in this repository; only group-level counts are published.', "23 December 2026"):
        assert want in source, f"{name}: the agreed licence wording or download date is missing: {want[:60]}"
    assert not re.search(r"to confirm", source, re.I), f"{name}: something is still marked 'to confirm'"
print("wording: nothing says we ran the test, that the gate caused the whole drop, or that anything is proven; licence wording and download date in place")

# --- 5. PDFs
for name, want in (("slides.pdf", 6), ("memo.pdf", 3)):
    raw = body = (ROOT / name).read_bytes()
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.S):
        try:
            body += zlib.decompress(m.group(1))
        except zlib.error:
            pass
    pages = len(re.findall(rb"/Type\s*/Page(?![s\w])", body))
    assert pages == want, f"{name}: {pages} pages, expected {want}"
    assert raw == (SITE / name).read_bytes(), f"{name}: the website has an older copy"
    for bad in (b"/" + b"Users/", b"127.0.0" + b".1", b"local" + b"host"):
        assert bad not in body, f"{name}: contains {bad}"
    print(f"{name}: {pages} pages, {len(raw) / 1e3:.0f} KB, nothing from this computer inside")

# --- 6. privacy
SKIP = {"_archive", "_review", ".quarto", "raw", "site_libs", "__pycache__"}
ships = [p for p in ROOT.rglob("*") if p.is_file() and p.name not in ("CLAUDE.md", ".DS_Store") and not SKIP & set(p.relative_to(ROOT).parts)]
raw_file = ROOT / "data" / "raw" / "cookie_cats.csv"
ids = {r[0] for r in csv.reader(raw_file.open())} - {"userid"} if raw_file.exists() else set()
long_ids = {i for i in ids if len(i) >= 6}
scanned = 0
for p in ships:
    if p.suffix in {".ttf", ".woff", ".png", ".pdf"}:
        continue
    text, scanned = p.read_text(errors="ignore"), scanned + 1
    if "OFL" in p.name:
        continue
    for what, pattern in (("home-folder path", "/" + r"Users/\w"), ("e-mail", r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}"), ("phone number", r"\+\d{2}[ -]?\d{4}[ -]?\d{4}\b"),
                          ("key", r"\b(?:sk|ghp|AKIA|AIza)[-_A-Za-z0-9]{16,}|(?i:api[_-]?key|password|secret)\s*[:=]\s*['\"]\w")):
        assert not re.search(pattern, text), f"{p.relative_to(ROOT)}: {what}"
    if p.suffix in {".csv", ".json", ".html", ".md"} and p.name != "search.json":
        hits = set(re.findall(r"(?<![\d.#&\w])\d{6,}(?![\d.\w])", text)) & long_ids
        assert not hits, f"{p.relative_to(ROOT)}: looks like a userid: {sorted(hits)[:3]}"
for p in (ROOT / "data" / "processed").glob("*.csv"):
    rows = list(csv.reader(p.open()))
    assert "userid" not in rows[0] and len(rows) < 60, f"{p.name}: player-level data?"
leaked = [p for d in ("_archive", "_review", "data") for p in (SITE / d).rglob("*") if p.is_file()] + [p for p in SITE.rglob("*.csv")]
assert not leaked, f"files that must not be on the website: {leaked[:3]}"
ignore = (ROOT / ".gitignore").read_text().split()
assert {"data/raw/*.csv", "CLAUDE.md", "_review/", ".venv", "*.env*"} <= set(ignore)
print(f"{scanned} text files scanned: no path, e-mail, phone, key or userid; raw file ignored by git and not on the website")
