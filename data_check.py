"""
Gate test readout: data check. Reads the raw CSV, changes nothing in it, and reports.

Run from the project folder:    python data_check.py

Reads : data/raw/cookie_cats.csv             (Kaggle download, never edited, never published)
Writes: data/processed/data_check.json       totals only: no userid and no player-level row
"""
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw" / "cookie_cats.csv"
OUT = ROOT / "data" / "processed" / "data_check.json"
COLUMNS = ["userid", "version", "sum_gamerounds", "retention_1", "retention_7"]

assert RAW.exists(), "data/raw/cookie_cats.csv is missing: download it from Kaggle (see data/SOURCES.md)"
sha = hashlib.sha256(RAW.read_bytes()).hexdigest()

# Everything is read as text first, so nothing is silently converted or dropped.
df = pd.read_csv(RAW, dtype=str, keep_default_na=False)
assert list(df.columns) == COLUMNS, f"columns changed: {list(df.columns)}"

blank = int((df.apply(lambda c: c.str.strip()) == "").sum().sum())
nullish = int(df.apply(lambda c: c.str.strip().str.lower().isin(["na", "n/a", "nan", "null", "none"])).sum().sum())
padded = int((df.apply(lambda c: c.str.strip()) != df).sum().sum())
whole = df["sum_gamerounds"].str.fullmatch(r"\d+")
rounds = pd.to_numeric(df["sum_gamerounds"], errors="coerce")
back = (df["retention_1"] == "True") | (df["retention_7"] == "True")

checks = [
    # name, what was found, did it pass
    ("Rows (one per player)", f"{len(df):,}", len(df) > 0),
    ("Duplicate userids", int(df["userid"].duplicated().sum()), not df["userid"].duplicated().any()),
    ("Missing values (blank or NA-style)", blank + nullish, blank + nullish == 0),
    ("Cells with stray spaces", padded, padded == 0),
    ("Versions", ", ".join(sorted(df["version"].unique())), set(df["version"]) == {"gate_30", "gate_40"}),
    ("Values in retention_1", ", ".join(sorted(df["retention_1"].unique())), set(df["retention_1"]) == {"True", "False"}),
    ("Values in retention_7", ", ".join(sorted(df["retention_7"].unique())), set(df["retention_7"]) == {"True", "False"}),
    ("Rounds that are not whole numbers of 0 or more", int((~whole).sum()), bool(whole.all())),
]
print(f"{'check':<50}{'found':<22}result")
for name, found, ok in checks:
    print(f"{name:<50}{str(found):<22}{'PASS' if ok else 'FAIL'}")

# Oddities: reported, not corrected.
top = rounds.nlargest(2)
odd = {
    "most_rounds_by_one_player": int(top.iloc[0]),
    "second_most_rounds": int(top.iloc[1]),
    "group_of_that_player": df.loc[top.index[0], "version"],
    "players_with_0_rounds": int((rounds == 0).sum()),
    "players_with_0_rounds_marked_as_returned_on_day_1_or_7": int(((rounds == 0) & back).sum()),
}
print("\noddities (kept in the data, both groups pooled)")
for k, v in odd.items():
    print(f"  {k.replace('_', ' ')}: {v:,}" if isinstance(v, int) else f"  {k.replace('_', ' ')}: {v}")

assert hashlib.sha256(RAW.read_bytes()).hexdigest() == sha, "the raw file changed while it was read"
print(f"\nSHA-256 {sha}")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({
    "rows": len(df), "sha256": sha,
    "checks": {n: {"found": f, "result": "PASS" if ok else "FAIL"} for n, f, ok in checks},
    "oddities": odd}, indent=2) + "\n")
assert all(ok for *_, ok in checks), "a data check failed"
