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

<p><a href="#features">Features</a> · <a href="#architecture">Architecture</a> · <a href="#quickstart">Quickstart</a> · <a href="#results">Results</a> · <a href="#roadmap">Roadmap</a></p>

<img src="assets/banner.svg" alt="R data wrangling coursework: load and clean, explore Melbourne property data, engineer dialogue features, fit random forest and XGBoost models." width="900">

</div>

## 📰 News

- **2026-12-03**: Illustrated README: mascot, comic strip and badge grid.
- **2026-12-03**: README rewritten; hard-coded paths in the R scripts made relative (PR #1).
- **2025-06-12**: Repository created; Task C and Task D scripts and dialogue data uploaded.


## Features

- **Task C, exploratory analysis (`Task_C.R` to `Task_C_6.R`)**: transaction volume by suburb, keyword-versus-price analysis, price/land-size correlation by property type, capital gains, price volatility, price prediction for selected suburbs.
- **Task D, predictive analysis (`Task_D*.R`)**: feature engineering on 434 student-chatbot dialogues (length, sentiment, response time and similar), baseline tree/regression model, improved models (random forest, XGBoost), model comparison in `Task_D_3_DIfferent_Model_Accuracies.R`, test-set prediction in `Task_D_5.R`.

## Architecture

```mermaid
flowchart LR
  subgraph C[Task C: property]
    P[property_transaction_victoria.csv] --> E[Clean + parse dates] --> Q[6 analysis questions] --> V[ggplot2 charts]
  end
  subgraph D[Task D: dialogue usefulness]
    U[dialogue_utterance_*.csv] --> F[Feature engineering]
    S[dialogue_usefulness_*.csv] --> M
    F --> M[Baseline then RF / XGBoost] --> R[RMSE on validation] --> T[Predict test scores]
  end
```

## Tech stack

R, tidyverse (readr, dplyr, tidyr, ggplot2, stringr, lubridate), tidytext, text2vec, caret, randomForest, xgboost, rpart, e1071, Metrics.

## Quickstart

1. Install packages:

```r
install.packages(c("tidyverse","lubridate","tidytext","text2vec","caret","randomForest",
                   "xgboost","rpart","rpart.plot","e1071","Metrics"))
```

2. Run from the repository root, since scripts read the CSV files by relative name:

```bash
Rscript Task_D_5.R      # dialogue pipeline; writes the test-set predictions CSV
Rscript Task_C.R        # property analysis (needs the property CSV, see below)
```

The dialogue CSVs (`dialogue_*_{train,validation,test}.csv`) are in the repo. The property dataset is **not**: `property_transaction_victoria` is a text file holding a OneDrive download link; save the CSV as `property_transaction_victoria.csv` in the repo root.

Status: the hard-coded `C:/Users/...` paths were replaced by relative paths in this README's PR; the scripts were not re-executed (the R packages above are not installed on the machine used for the edit).

## Project structure

```
Task_C*.R                          property EDA scripts (6 questions)
Task_D*.R                          dialogue-usefulness feature engineering and models
Task_D_3_DIfferent_Model_Accuracies.R   model comparison
dialogue_utterance_*.csv           chat transcripts (train / validation / test)
dialogue_usefulness_*.csv          Likert usefulness scores (1-5)
property_transaction_victoria      pointer to the property CSV (not the data)
```

## Results

No metrics are recorded in the repository (scripts print RMSE/R-squared when run), so none are quoted here.

## Notes

University assignment code; the datasets and the task wording belong to the course. Treat it as a coursework portfolio piece, not a production system. No LICENSE file is present.

## Roadmap

- Commit a rendered report (R Markdown or Quarto) with the plots and validation RMSE.
- Add `renv.lock` for reproducible package versions.
- Host the property CSV or a small sample so the Task C scripts run out of the box.
