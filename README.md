<div align="center">

<img src="assets/logo.svg" alt="logo" width="120" height="120">

# Shell-R-DataWrangling

**R data-science coursework: exploratory analysis of Melbourne property transactions (2010-2023) and models that predict how useful students rated a GPT-4o study chatbot.**

![R](https://img.shields.io/badge/R-4.x-276DC3?logo=r&logoColor=white)
![tidyverse](https://img.shields.io/badge/tidyverse-dplyr%20%7C%20ggplot2-1A162D)
![caret](https://img.shields.io/badge/caret-randomForest%20%7C%20xgboost-orange)
![Type](https://img.shields.io/badge/type-university%20coursework-lightgrey)

<p><a href="#features">Features</a> · <a href="#architecture">Architecture</a> · <a href="#quickstart">Quickstart</a> · <a href="#results">Results</a> · <a href="#roadmap">Roadmap</a></p>

<img src="assets/banner.svg" alt="R data wrangling coursework: load and clean, explore Melbourne property data, engineer dialogue features, fit random forest and XGBoost models." width="900">

</div>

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
