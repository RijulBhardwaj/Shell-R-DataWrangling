# Upgrade decisions (v2)

## Research (URLs)
- Dataset: https://huggingface.co/KalsusEvening/Melbourne_Housing_Regression/blob/main/melb_data.csv (card: MIT),
  original Kaggle Melbourne Housing Snapshot is CC BY-NC-SA 4.0 per https://api.openml.org/d/43447 -> download at runtime, do not commit.
- DataVic median house/unit by suburb time series (CC BY): https://discover.data.vic.gov.au/en_AU/dataset/victorian-property-sales-report-median-house-by-suburb-time-series
  Files live on www.land.vic.gov.au, which answers HTTP 403 (Cloudflare challenge) to scripted clients; not worked around.
- Market: AVM accuracy is vendor-reported, wide misses documented: https://www.urban.com.au/expert-insights/investing/unders-and-overs-apms-askew-market-price-estimates-upsetting-domain-agents-listings-aplenty ,
  https://www.choice.com.au/money/property/buying/articles/property-valuations-and-price-estimates ,
  https://www.microburbs.com.au/avm-accuracy-whitepaper (vendor). Users complain: one number, no error bar.
- Technique: quantile GBM + conformal calibration (CQR): https://www.arxiv.org/pdf/2406.07449 , https://arxiv.org/pdf/2312.06531v2 (AVM, heteroscedasticity).
- Persona: first-home buyer / buyer's advocate screening an asking price.

## Table
| Feature | Elephant (repo memory) | Goldfish (fresh eyes) | Verdict |
|---|---|---|---|
| Synthetic-only data | original CSV is 403 | fake numbers are meaningless | IMPROVE: real melb_data default |
| Explore/map/suburb table | works, needs lat/long | clear | KEEP |
| Point estimator | HistGB log-price, >255 suburbs breaks categorical | one number, no error | IMPROVE: more features, cap categories |
| Fair-price checker | +/-10% rule only | "how sure?" unanswered | ADD: 80% CQR interval, 80.0% held-out coverage |
| Comparable sales | needs lat/long/type | buyers trust real sales | ADD: weighted nearest sales |
| Rental yield | no rent column in any found dataset | n/a | CUT (no data) |
| DataVic suburb median trend | host blocks scripts | would be nice | CUT (blocked); listings span only 20 months |
| Task C coursework tab | description/address missing in real data; degrade | niche | KEEP |
| Chatbot page | user: keep as is | - | KEEP |
