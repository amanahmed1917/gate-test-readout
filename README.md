# Keep the first gate at level 30

**[Read the readout](https://amanahmed1917.github.io/gate-test-readout/)** or [try to break the result](https://amanahmed1917.github.io/gate-test-readout/tryit.html).

**In the Cookie Cats A/B test, the group that met its first gate at level 40 came back less on day 7: about 8 fewer returning players per 1,000 installs (-0.82 percentage points, 95% interval -1.33 to -0.31). The test does not show that a later gate is safe, so the gate should stay at level 30.**

An independent readout of a public practice dataset, written as if for the product manager. I did not run this test and have no link to the studio, Tactile Entertainment.

![The interactive page in our harshest case: 789 missing gate-30 players, none of whom came back. Gate 40 is not clearly worse, but it still fails the 0.5-point rule](figures/tryit.png)

## What makes this different

This is a famous dataset, and most write-ups stop at a small p-value. This one asks how far the result can be trusted.

- **A warning sign, investigated.** The groups are 789 players apart, which is suspicious for a 50/50 split. The whole gap is among players with under 30 rounds, so its cause probably came before the gate.
- **The main doubt, stated.** About half of the drop may have been there before the gate: 0.37 to 0.50 of the 0.82 points, depending on the cut-off. This was checked after seeing the data. It is a clue, not proof.
- **Two questions, kept apart.** "Is gate 40 clearly worse?" and "Has gate 40 shown it is safe to ship?" Keeping gate 30 needs only a "no" to the second.
- **You can break it.** If none of the missing players had come back, it takes 755 of them before "clearly worse" fails, and 2,010 before gate 40 passes our rule.
- **A rule that admits how strict it is.** If the two gates were truly equal, gate 40 would still pass only about 48% of the time.

The results were already public when we chose this rule, so we show the decision at three limits: 0.25, 0.5 and 1.0 points. Gate 40 fails at 0.25 and 0.5 in the real data and in both stress tests. At 1.0 the stress tests are too close to call.

## The four pieces

| Piece | What it is for |
|---|---|
| `index.qmd` | Landing page: the decision in one screen |
| `memo.qmd`, `memo.pdf` | The decision, evidence, confidence and main doubt in two pages, plus an appendix |
| `slides.qmd`, `slides.pdf` | The decision in five slides, plus an appendix |
| `tryit.qmd` | Add missing players and see when the answer changes |

## How it works

1. `data_check.py` checks the raw file: rows, duplicates, missing values, allowed values, fingerprint.
2. `analysis.py` works out every number and writes it to `data/processed/key_numbers.json` with its code line. It stops if a claim in the text is no longer true.
3. `charts.py` draws the charts. Colours, fonts and sizes come from `design/tokens.json`.
4. `check_tryit.js` and `check_numbers.py` compare every figure in every piece with `key_numbers.json`.

## Rebuild it

You need Python 3.14, [Quarto](https://quarto.org) and Google Chrome (it prints the PDFs).

1. Download the data from [Kaggle](https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats) and save it as `data/raw/cookie_cats.csv`. The raw file is not in this repository.
2. Then run:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
VENV=.venv sh build.sh
```

The site is written to `_site/`. To see it, run `quarto preview`. The interactive page needs a web server, so opening its file directly will not work.

## Limits

- The file has no level reached, revenue, dates, country or device. Rounds played are not levels.
- We assume the plan was a 50/50 split. We can't see how the studio assigned players or collected the data.
- The 0.5-point limit is an illustrative choice, not the studio's.
- The stress tests cover missing players only. If the groups hold different types of player, no head count can repair it.
- Why the gate-40 group came back less is not known. The gate may explain part of the drop, not necessarily all of it.

## Data and licence

Cookie Cats A/B test, from [Kaggle](https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats), first released through a DataCamp project. **Licence:** Kaggle lists the licence as "Other (specified in description)". We treat the raw file as not shareable, so it is not in this repository; only group-level counts are published. Downloaded on 23 December 2026. Details and the file's fingerprint are in [`data/SOURCES.md`](data/SOURCES.md).

Fonts: Inter and Source Serif 4, SIL Open Font License 1.1 (in `design/fonts`).

By Aman Ahmed. An independent personal project, not affiliated with Tactile Entertainment.
