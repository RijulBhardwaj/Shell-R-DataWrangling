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

    def predict(self, row: dict) -> float:
        x = pd.DataFrame([{f: row.get(f, np.nan) for f in self.features}])
        with threadpool_limits(limits=1):
            return float(np.expm1(self.pipeline.predict(x))[0])

    def assess(self, row: dict, asking_price: float, band: float = 0.10) -> dict:
        """Compare an asking price with the model estimate. band = +/- fraction treated as fair."""
        est = self.predict(row)
        diff = (asking_price - est) / est
        verdict = "over-priced" if diff > band else "under-priced" if diff < -band else "about fair"
        return {"estimate": est, "asking": asking_price, "diff_pct": diff * 100, "verdict": verdict,
                "typical_error_pct": self.median_ape * 100}


def add_sale_time(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["sale_time"] = df["sold_date"].dt.year + (df["sold_date"].dt.dayofyear - 1) / 365.25
    return df


def train(df: pd.DataFrame, seed: int = 42, test_size: float = 0.2) -> Estimator:
    df = add_sale_time(df)
    nums = [c for c in NUM_CANDIDATES if c in df.columns and df[c].notna().mean() > 0.5]
    feats = CAT + nums
    d = df.dropna(subset=["price"]).copy()
    if len(d) < 50:
        raise ValueError("Need at least 50 priced rows to train the estimator")
    x = d[feats].copy()
    for c in CAT:
        x[c] = x[c].astype(str)
    y = d["price"].astype(float)
    xtr, xte, ytr, yte = train_test_split(x, y, test_size=test_size, random_state=seed)
    pre = ColumnTransformer(
        [("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CAT)],
        remainder="passthrough")
    model = HistGradientBoostingRegressor(
        categorical_features=list(range(len(CAT))), max_iter=300, learning_rate=0.08,
        random_state=seed)
    with threadpool_limits(limits=1):  # avoids OpenMP oversubscription on small shared hosts
        pipe = Pipeline([("pre", pre), ("gb", model)]).fit(xtr, np.log1p(ytr))
        pred = np.expm1(pipe.predict(xte))
    return Estimator(pipe, feats, float(mean_absolute_error(yte, pred)), float(r2_score(yte, pred)),
                     float(np.median(np.abs(pred - yte) / yte)), len(xtr), len(xte),
                     float(mean_absolute_error(yte, np.full(len(yte), ytr.median()))))
