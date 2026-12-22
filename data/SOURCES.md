# Data sources

## Cookie Cats A/B test

| Item | Value |
|---|---|
| Dataset | Mobile Games A/B Testing - Cookie Cats |
| Where we got it | Kaggle: https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats |
| Uploader | Kaggle user `mursideyarkin` (from the page address) |
| Download date | 23 December 2026 |
| Licence | Kaggle lists the licence as "Other (specified in description)". We treat the raw file as not shareable, so it is not in this repository; only group-level counts are published. |
| File | `data/raw/cookie_cats.csv`, 2,707,297 bytes, never edited |
| Rows | 90,189, one per player |
| SHA-256 of the file used | `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd` |

The row count and checksum are produced by `data_check.py` and saved in `data/processed/data_check.json`.

**Where it came from before Kaggle.** The data was first released through a DataCamp project. The game is
made by Tactile Entertainment. We cannot see how the studio assigned players or collected the data.

**Columns:** userid; version (gate_30 or gate_40); sum_gamerounds (rounds in the first 14 days);
retention_1 and retention_7 (came back 1 day and 7 days after installing).

**Not in the file:** level reached, revenue, dates, country, device.

**What we publish:** group-level counts only. The raw file is ignored by git, and no userid is written to
any processed or web file.

## The split check

Microsoft Research, "Diagnosing Sample Ratio Mismatch in A/B Testing", 14 September 2020, read on
23 December 2026. Paraphrased: Microsoft uses a cautious cut-off, p below 0.0005, and says the results of a
test with a mismatch should not be trusted until its root cause is found.
https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/
