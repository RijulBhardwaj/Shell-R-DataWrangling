"""SYNTHETIC demo listings (random, NOT real sales). Only for trying the app without the course CSV."""
from __future__ import annotations

import numpy as np
import pandas as pd

# suburb: (lat, lon, base price multiplier)
SUBURBS = {"Toorak": (-37.84, 145.01, 2.6), "Brighton": (-37.91, 144.99, 2.2), "Richmond": (-37.82, 145.00, 1.3),
           "Glen Waverley": (-37.88, 145.16, 1.4), "Clyde North": (-38.10, 145.35, 0.85),
           "Footscray": (-37.80, 144.90, 1.0), "Doncaster East": (-37.78, 145.17, 1.5),
           "Rowville": (-37.93, 145.23, 1.0)}


def make_demo(n: int = 3000, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    subs = rng.choice(list(SUBURBS), n)
    ptype = rng.choice(["house", "unit", "townhouse", "apartment"], n, p=[.5, .2, .15, .15])
    bed = np.where(ptype == "house", rng.integers(2, 6, n), rng.integers(1, 4, n))
    bath = np.clip(bed // 2 + rng.integers(0, 2, n), 1, 4)
    land = np.where(ptype == "house", rng.normal(600, 150, n).clip(150), rng.normal(120, 40, n).clip(30))
    lat = np.array([SUBURBS[s][0] for s in subs]) + rng.normal(0, .01, n)
    lon = np.array([SUBURBS[s][1] for s in subs]) + rng.normal(0, .01, n)
    mult = np.array([SUBURBS[s][2] for s in subs])
    date = pd.to_datetime("2021-01-01") + pd.to_timedelta(rng.integers(0, 365 * 4, n), unit="D")
    trend = 1 + 0.03 * (date.year - 2021)
    tfac = np.select([ptype == "house", ptype == "townhouse"], [1.0, .8], .6)
    price = (250_000 + 110_000 * bed + 60_000 * bath + 350 * land) * mult * tfac * trend * rng.lognormal(0, .12, n)
    return pd.DataFrame({
        "Sold Date": date.strftime("%Y-%m-%d"), "Suburb": subs, "Price": [f"${p:,.0f}" for p in price],
        "Property Type": ptype, "Bedrooms": bed, "Bathrooms": bath, "Land Size": land.round(0),
        "Latitude": lat, "Longitude": lon,
        "Full Address": [f"{i % 400 + 1} Demo St, {s}" for i, s in enumerate(subs)],
        "Description": ["Spacious renovated modern family home near schools" if i % 2 else
                        "Stunning location with garden and parking" for i in range(n)],
    })
