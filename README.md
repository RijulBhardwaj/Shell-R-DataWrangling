<div align="center">

<table>
<tr>
<td width="170" align="center"><img src="assets/mascot.svg" width="140" alt="Cartoon hermit crab in a cowboy hat with an R badge on its shell, holding a lasso."></td>
<td>
<h1>Shell-R-DataWrangling</h1>
<b>R coursework: exploratory analysis of Melbourne property transactions</b><br>
<b>and models of how useful students found a study chatbot.</b>
</td>
</tr>
</table>

<p align="center">
<a href="#quickstart"><img src="https://img.shields.io/badge/QUICK_START-RUN_IT-22C55E?style=for-the-badge&labelColor=0D1117" alt="QUICK START: RUN IT"></a>
<img src="https://img.shields.io/badge/R-4.X-276DC3?style=for-the-badge&labelColor=0D1117" alt="R: 4.X">
<img src="https://img.shields.io/badge/TASKS-C_%2B_D-F59E0B?style=for-the-badge&labelColor=0D1117" alt="TASKS: C + D">
<img src="https://img.shields.io/badge/TYPE-COURSEWORK-64748B?style=for-the-badge&labelColor=0D1117" alt="TYPE: COURSEWORK">
<img src="https://img.shields.io/badge/STACK-TIDYVERSE_%2B_CARET-1A162D?style=for-the-badge&labelColor=0D1117" alt="STACK: TIDYVERSE + CARET">
</p>
<p align="center">
<img src="https://img.shields.io/badge/R-276DC3?style=flat&logo=r&logoColor=white" alt="R">
<img src="https://img.shields.io/badge/tidyverse-1A162D?style=flat" alt="tidyverse">
<img src="https://img.shields.io/badge/ggplot2-FF6F61?style=flat" alt="ggplot2">
<img src="https://img.shields.io/badge/caret-F97316?style=flat" alt="caret">
<img src="https://img.shields.io/badge/randomForest-16A34A?style=flat" alt="randomForest">
<img src="https://img.shields.io/badge/XGBoost-1A8CFF?style=flat" alt="XGBoost">
</p>
<!-- LIVE_DEMO -->

<img src="https://readme-typing-svg.demolab.com/?font=Fira+Code&color=22C55E&background=0D1117&width=600&center=true&vCenter=true&lines=Rscript+Task_D_5.R" alt="Animated terminal line typing: Rscript Task_D_5.R">

<img src="assets/story.svg" width="100%" alt="Comic strip: a cowboy hermit crab faces wild CSV files, wrangles them with tidyverse and caret, and ends up with two tasks: six property EDA questions and random forest plus XGBoost models.">

<p><a href="#features">Features</a> · <a href="#use-cases">Use cases</a> · <a href="#architecture">Architecture</a> · <a href="#quickstart">Quickstart</a> · <a href="#results">Results</a> · <a href="#limitations">Limitations</a></p>

<img src="assets/banner.svg" alt="R data wrangling coursework: load and clean, explore Melbourne property data, engineer dialogue features, fit random forest and XGBoost models." width="900">

</div>

[![ci](https://github.com/RijulBhardwaj/shell-r-datawrangling/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/RijulBhardwaj/shell-r-datawrangling/actions/workflows/ci.yml)
[![Deploy to Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=RijulBhardwaj/shell-r-datawrangling&branch=main&mainModule=streamlit_app.py)

## Overview

This repository holds university coursework in R: **Task C** explores Victorian property sales (six questions) and **Task D** builds features and models for how useful students found a study chatbot. The original R scripts are kept untouched. On top of them sits **Melbourne Property Explorer**, a Python/Streamlit app: a buyer and renter tool for exploring sales and screening asking prices, plus a second page that reproduces the chatbot-usefulness models and states honestly how well they work.

**Live app:** [https://rijulbhardwaj-shell-r-datawrangling-streamlit-app-ccr-89-4br3fw.streamlit.app/](https://rijulbhardwaj-shell-r-datawrangling-streamlit-app-ccr-89-4br3fw.streamlit.app/)

## Screenshots

<img src="docs/screenshots/explore.png" width="49%" alt="Explore real Melbourne sales">
<img src="docs/screenshots/compare.png" width="49%" alt="Compare suburbs">
<img src="docs/screenshots/estimator.png" width="49%" alt="Price estimator with calibrated 80% range">

## Features

- **Property page:** filters (suburb, type, bedrooms, price, distance to CBD), price histogram, monthly median trend, map (needs latitude and longitude), suburb comparison table, and a "Coursework questions" tab with pandas ports of `Task_C.R` to `Task_C_6.R`.
- **Price estimator:** `HistGradientBoostingRegressor` on log price with suburb and type as categoricals, plus bedrooms, bathrooms, land size, distance, parking and sale date. It shows held-out MAE, R2, median absolute percentage error and two baselines (predict the median; suburb+type median). Enter an asking price to get over-priced, about fair or under-priced (more than +/-10% off the estimate) and an 80% price range from conformalised quantile regression (CQR); an asking price outside the range is flagged.
- **Comparable sales:** the 6 most similar past sales (same type, near in bedrooms, bathrooms, land size and distance, same suburb preferred).
- **Chatbot usefulness page:** port of `Task_D_3_DIfferent_Model_Accuracies.R` with per-dialogue features, log1p and z-scoring, random forest, SVM and gradient boosting against a majority-class baseline, validation and 5-fold CV metrics, feature importance, Spearman correlations and per-dialogue prediction.

## Use cases

- **Home buyer or buyer's advocate** screening listings: is this asking price plausible, how wide is the uncertainty, and what did similar places actually sell for? Free portal valuations give one number and no stated error; here the held-out error, a calibrated range and the comparable sales sit side by side.
- **Renter or analyst** comparing suburbs by median price, volume and distance to the CBD.
- **Course marker or reviewer** checking the Task D models, including a toggle that reproduces the original R filter.
- **Student** learning the R-to-pandas port of a tidyverse analysis.

## Architecture

```mermaid
flowchart LR
  UI["streamlit_app.py: UI"] --> P["property.py: cleaning, joins, Task C ports"]
  UI --> E["estimator.py: price model and CQR range"]
  UI --> DG["dialogue.py: Task D features and models"]
  UI --> RD["realdata.py: Melbourne housing loader"]
  UI --> DM["demo_data.py: synthetic demo data"]
```

## Data

The original coursework CSV (`property_transaction_victoria`, a private OneDrive link) is dead (HTTP 403). The
property page now defaults to **real Melbourne sales**: the Kaggle "Melbourne Housing Snapshot" (`melb_data.csv`,
13,580 sales, Jan 2016 - Sep 2017, scraped from Domain by Tony Pino), fetched at runtime from a Hugging Face
copy and cached in the temp dir. It is **not committed**: the Hugging Face card says MIT but the original Kaggle
licence is CC BY-NC-SA 4.0 (non-commercial, share-alike), so redistribution is not clearly allowed. Use it for
non-commercial/educational purposes. `realdata.py` maps its columns to the app schema (`Type` h/u/t to
house/unit/townhouse, `Bedroom2`, `Bathroom`, `Car`, `Landsize`, `Lattitude`...). It has no description column
and no rent column, so the keyword question degrades and **rental yield is not offered**. Prices are 2016-17.
Sidebar alternatives: upload your own CSV (columns below), a local `property_transaction_victoria.csv`, or
clearly labelled synthetic demo data.

Expected upload columns (case and spaces/dashes ignored): `sold_date`, `suburb`, `price`, `property_type`
(required); `bedrooms`, `bathrooms`, `land_size`, `latitude`+`longitude` or `distance` (km to CBD), `parking`,
`full_address`, `description`, `building_area`, `year_built` (optional).

## Quickstart

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
streamlit run streamlit_app.py
```

Python 3.13. The app downloads the real data on first load (needs outbound access to huggingface.co).

### R scripts

The shell side of this repo is the command-line workflow for running the R scripts; there are no `.sh` files.

```bash
Rscript Task_D_5.R                              # dialogue pipeline, writes the test-set predictions CSV
Rscript Task_D_3_DIfferent_Model_Accuracies.R   # RF / SVM / XGBoost accuracy comparison
Rscript Task_C.R                                # property analysis; each Task_C_N.R is one question
```

Install the R packages with `install.packages(c("tidyverse","lubridate","tidytext","text2vec","caret","randomForest","xgboost","rpart","rpart.plot","e1071","Metrics"))`. Scripts read CSVs by relative name, so run them from the repository root. They were not re-executed after their paths were made relative.

### Tests

```bash
python -m pytest -q
ruff check .
```

18 tests cover cleaning, the Task C ports, the estimator, dialogue features and AppTest smoke tests.

### Deploy

[![Deploy to Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=RijulBhardwaj/shell-r-datawrangling&branch=main&mainModule=streamlit_app.py)

On share.streamlit.io: repository `RijulBhardwaj/shell-r-datawrangling`, branch `main`, main file `streamlit_app.py`, Python 3.13. Secrets: none.

## Results

### Price estimator

Source: real `melb_data.csv`, 13,580 sales, random 80/20 split, seed 42. Held-out test = 2,716 sales; 10,864 train (of which 25% used to calibrate the interval).

| Model | MAE | R2 | median abs % error |
|---|---|---|---|
| Predict overall median (baseline) | $439,350 | - | - |
| Suburb+type median (baseline) | $245,086 | - | - |
| Gradient boosting, original features | $169,172 | 0.813 | 11.8% |
| Gradient boosting + building area, year built, lat/long (shipped) | $152,096 | 0.840 | 10.5% |

The 80% interval covered 80.0% of held-out sales. Random split, not time-ordered; in-sample suburbs only; the data
spans 20 months of 2016-17 so market drift is barely tested.

### Chatbot usefulness

Source: the dialogue CSVs in this repo, 1-5 Likert score (majority class is 4). Random seed 123, scaler fitted on train only (the R scripts scale each split separately).

| Setup | n train / val | Best model | Accuracy | Majority baseline |
|---|---|---|---|---|
| All dialogues, validation split | 303 / 65 | SVM (RBF) | 0.462 | 0.400 |
| All dialogues, 5-fold CV on train+val | 368 | SVM (RBF) | 0.389 | 0.397 |
| R filter reproduced (`duration < 1000`) | 23 / 5 | gradient boosting (ties baseline) | 0.60 | 0.60 |

Finding: simple length/timing statistics barely predict the rating; in cross-validation no model clearly beats
always guessing 4. The R scripts' `dialogue_duration < 1000` filter (seconds) looks unintended: durations are
wall-clock gaps (median about a day), so it keeps only 26 of 303 training dialogues, and any accuracy
from that setup is noise. The app has a toggle that reproduces it.

### Verification against R

Not done. `Rscript` is not installed in the build environment, the property CSV is unavailable, and no R outputs are
saved in the repo. The dialogue feature logic was checked by unit test against hand-computed values
(`nchar`, `\\w+` word count, duration), and the 26-dialogue count came from the R filter logic ported to pandas.
Python models (sklearn) are not bit-identical to R's `randomForest`/`e1071`/`xgboost`.

## Limitations

- The estimator uses a random split, not a time-ordered one, so it can look better than true forecasting; it has no location information beyond suburb and distance.
- The keyword tokenizer approximates tidytext.
- `Task_D.R` and `Task_D_1.R` are byte-identical copies, and `script_1.R` is an empty scratch file; all were left in place with the other original R scripts, along with `example1.R`.
- `property_transaction_victoria` is a text pointer to the original property CSV download, which is no longer reachable.

## Project structure

```text
streamlit_app.py      Streamlit UI
property.py           Cleaning, joins, derived features; Task C ports
estimator.py          Price estimator and conformal range
dialogue.py           Task D features and models
realdata.py           Melbourne housing loader and column mapping
demo_data.py          Synthetic demo data
Task_C*.R             Original R: property EDA (6 questions)
Task_D*.R             Original R: dialogue features and models
dialogue_*.csv        Chatbot dialogue datasets
tests/                pytest suite
docs/                 Screenshots and DECISIONS.md
```

## Notes

University assignment code; the datasets and task wording belong to the course. No LICENSE file is present.

<!-- ai-profile:start -->
## Author

Built by **Rijul Bhardwaj**, AI Engineer at Accion Labs (Bengaluru, India).

[Portfolio](https://personal-website.rijul-ec21.workers.dev/) · [GitHub](https://github.com/RijulBhardwaj) · [LinkedIn](https://www.linkedin.com/in/rijul-bhardwaj-22206629a)

To cite this project, use **Cite this repository** on the GitHub page (from `CITATION.cff`).
<!-- ai-profile:end -->
