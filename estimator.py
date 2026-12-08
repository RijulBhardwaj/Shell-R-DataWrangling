"""Price estimator: gradient boosting on log(price) with a held-out evaluation."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder
from threadpoolctl import threadpool_limits

CAT = ["suburb", "property_type"]
NUM_CANDIDATES = ["bedrooms", "bathrooms", "land_size", "distance", "parking", "sale_time"]
EXTRA_NUM = ["building_area", "year_built", "latitude", "longitude"]
COVERAGE = 0.80  # nominal coverage of the prediction interval


@dataclass
class Estimator:
    pipeline: Pipeline
    features: list[str]
    mae: float
    r2: float
    median_ape: float
    n_train: int
    n_test: int
    baseline_mae: float
    suburb_baseline_mae: float = float("nan")
    interval_q: float = 0.0  # conformal widening in log-price units
    coverage: float = float("nan")  # empirical coverage of the interval on the held-out test split
    lo_model: Pipeline | None = None
    hi_model: Pipeline | None = None

    def predict(self, row: dict) -> float:
        x = pd.DataFrame([{f: row.get(f, np.nan) for f in self.features}])
        with threadpool_limits(limits=1):
            return float(np.expm1(self.pipeline.predict(x))[0])

    def predict_interval(self, row: dict) -> tuple[float, float, float]:
        """(low, estimate, high): conformalised quantile regression, nominal COVERAGE."""
        x = pd.DataFrame([{f: row.get(f, np.nan) for f in self.features}])
        with threadpool_limits(limits=1):
            lo = float(self.lo_model.predict(x)[0]) - self.interval_q
            hi = float(self.hi_model.predict(x)[0]) + self.interval_q
            mid = float(self.pipeline.predict(x)[0])
        lo, hi = min(lo, mid), max(hi, mid)
        return float(np.expm1(lo)), float(np.expm1(mid)), float(np.expm1(hi))

    def assess(self, row: dict, asking_price: float, band: float = 0.10) -> dict:
        """Like the point-estimate check, plus: asking outside the interval is flagged as clearly off."""
        lo, est, hi = self.predict_interval(row)
        diff = (asking_price - est) / est
        verdict = "over-priced" if diff > band else "under-priced" if diff < -band else "about fair"
        return {"estimate": est, "low": lo, "high": hi, "asking": asking_price, "diff_pct": diff * 100,
                "verdict": verdict, "outside_interval": not (lo <= asking_price <= hi),
                "typical_error_pct": self.median_ape * 100}


def add_sale_time(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["sale_time"] = df["sold_date"].dt.year + (df["sold_date"].dt.dayofyear - 1) / 365.25
    return df


def train(df: pd.DataFrame, seed: int = 42, test_size: float = 0.2, extra: bool = True) -> Estimator:
    df = add_sale_time(df)
    nums = [c for c in (NUM_CANDIDATES + (EXTRA_NUM if extra else [])) if c in df.columns and df[c].notna().mean() > 0.5]
    feats = CAT + nums
    d = df.dropna(subset=["price"]).copy()
    if len(d) < 50:
        raise ValueError("Need at least 50 priced rows to train the estimator")
    x = d[feats].copy()
    for c in CAT:
        x[c] = x[c].astype(str)
    y = d["price"].astype(float)
    xtr, xte, ytr, yte = train_test_split(x, y, test_size=test_size, random_state=seed)
    xfit, xcal, yfit, ycal = train_test_split(xtr, ytr, test_size=0.25, random_state=seed)

    def make(**kw) -> Pipeline:
        pre = ColumnTransformer(
            [("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1,
                                          max_categories=250), CAT)],  # HistGB allows <=255 categories
            remainder="passthrough")
        gb = HistGradientBoostingRegressor(categorical_features=list(range(len(CAT))), max_iter=300,
                                           learning_rate=0.08, random_state=seed, **kw)
        return Pipeline([("pre", pre), ("gb", gb)])

    a = (1 - COVERAGE) / 2
    with threadpool_limits(limits=1):  # avoids OpenMP oversubscription on small shared hosts
        pipe = make().fit(xfit, np.log1p(yfit))
        lo_m = make(loss="quantile", quantile=a).fit(xfit, np.log1p(yfit))
        hi_m = make(loss="quantile", quantile=1 - a).fit(xfit, np.log1p(yfit))
        # conformalised quantile regression (Romano et al. 2019): widen by the calibration-set score quantile
        lc, hc, yc = lo_m.predict(xcal), hi_m.predict(xcal), np.log1p(ycal)
        score = np.maximum(lc - yc, yc - hc)
        n = len(score)
        q = float(np.quantile(score, min(1.0, np.ceil((n + 1) * COVERAGE) / n)))
        # point model for reporting is refit on all training data (fit + calibration)
        pipe = make().fit(xtr, np.log1p(ytr))
        pred = np.expm1(pipe.predict(xte))
        lt, ht = lo_m.predict(xte) - q, hi_m.predict(xte) + q
    cover = float(np.mean((np.log1p(yte) >= lt) & (np.log1p(yte) <= ht)))
    sub_med = ytr.groupby([xtr["suburb"], xtr["property_type"]]).median()
    fallback = float(ytr.median())
    sb = np.array([sub_med.get((su, t), fallback) for su, t in zip(xte["suburb"], xte["property_type"], strict=True)])
    return Estimator(pipe, feats, float(mean_absolute_error(yte, pred)), float(r2_score(yte, pred)),
                     float(np.median(np.abs(pred - yte) / yte)), len(xtr), len(xte),
                     float(mean_absolute_error(yte, np.full(len(yte), fallback))),
                     float(mean_absolute_error(yte, sb)), q, cover, lo_m, hi_m)
