# Does a later gate bring players back?

**[See the answer](https://amanahmed1917.github.io/gate-test-readout/)** or [explore the test yourself](https://amanahmed1917.github.io/gate-test-readout/tryit.html).

**Not in this test. With the first gate at level 40 instead of 30, more players kept going past 30 rounds, but the lead had faded by 150. On day 7, about 8 fewer players came back for every 1,000 installs (-0.82 percentage points, 95% interval -1.33 to -0.31). I'd keep the gate at level 30.**

Aman Ahmed, December 2026. The data is the Cookie Cats A/B test from Kaggle, a mobile puzzle game where a gate makes players wait or pay before they go on. I did not run this test and have no link to the studio, Tactile Entertainment.

![Follow the players: of every 100 players who reached 20 rounds, 54.6 reached 50 rounds with the gate at level 30 and 57.2 with it at level 40. A curve shows the lead of gate 40 rising after 30 rounds and fading by 150](figures/tryit.png)

## What I found

- **Players got further for a while.** Of every 100 players who had reached 20 rounds, 57.2 went on to 50 with the later gate, against 54.6. The two groups were level at 30 rounds, and by 150 it is too close to call. I found this after looking at the data, so it is exploratory.
- **Fewer of them came back.** On day 7, 182 of every 1,000 players returned with the later gate, against 190.
- **About half of that gap may have nothing to do with the gate.** It traces back to players who stopped before 30 rounds, probably too early to have met one: 0.37 to 0.50 of the 0.82 points. The groups are also 789 players apart, when chance alone would usually keep a 50/50 split within about 590.
- **Even in the harshest check, the loss could be bigger than I'd accept.** I would accept a day-7 loss of up to 0.5 points, which I call my safety line. If 789 gate-30 players had gone missing and none had come back, gate 40 would still miss it. It takes 2,010 missing players before gate 40 clears the line.
- **The best case against me is revenue.** The file says nothing about who paid. If getting more players past the 30s turned out to be worth money, I'd test again, with about twice as many players, once someone can explain the uneven split.

The results were already public when I set the safety line, so the memo shows it at 0.25, 0.5 and 1.0 points. It is also strict: if the two gates were truly equal, gate 40 would clear it only about 48% of the time.

## The four pieces

| Piece | What it is for |
|---|---|
| `index.qmd` | The answer and the main picture in one screen |
| `tryit.qmd` | Explore the test: follow the players, then try to break the day-7 result |
| `slides.qmd`, `slides.pdf` | The story in six slides, plus an appendix |
| `memo.qmd`, `memo.pdf` | The reasoning in two pages, plus an appendix |

## How it works

1. `data_check.py` checks the raw file: rows, duplicates, missing values, allowed values, fingerprint.
2. `analysis.py` works out every number and writes `data/processed/key_numbers.json` and `reached.csv` (group counts for each round number). It stops if a claim in the text is no longer true.
3. `charts.py` draws the charts. Colours, fonts and sizes come from `design/tokens.json`: teal is gate 30 and amber is gate 40, everywhere.
4. `check_tryit.js` and `check_numbers.py` compare every figure in every piece with those two files.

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

- The file has no level reached, revenue, dates, country or device. Rounds played only stand in for levels.
- I assume the plan was a 50/50 split. I can't see how the studio assigned players or collected the data.
- The 0.5-point safety line is my own choice, not the studio's.
- The harshest check covers missing players only. If the groups hold different types of player, no head count can repair it.
- Rounds cover 14 days and the return is measured on day 7, so I do not claim that one caused the other.
- Fewer gate-40 installs reached 20 rounds in the first place, so the two groups may already have differed there.

## Data and licence

Cookie Cats A/B test, from [Kaggle](https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats), first released through a DataCamp project. **Licence:** Kaggle lists the licence as "Other (specified in description)". I treat the raw file as not shareable, so it is not in this repository; only group-level counts are published. Downloaded on 23 December 2026. Details and the file's fingerprint are in [`data/SOURCES.md`](data/SOURCES.md).

Fonts: Inter and Source Serif 4, SIL Open Font License 1.1 (in `design/fonts`).

By Aman Ahmed. A personal project, not affiliated with Tactile Entertainment.
