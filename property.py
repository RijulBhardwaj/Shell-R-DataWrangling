"""pandas port of the Task C wrangling (Melbourne / Victoria property transactions).

Column names follow what the R scripts assume after lower-casing and replacing spaces/dashes
with underscores: sold_date, suburb, price, property_type, bedrooms, bathrooms, land_size,
full_address, description. Optional (used by the app if present): latitude, longitude,
distance (km to CBD), parking.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

VALID_TYPES = ["house", "unit", "townhouse", "apartment"]
CBD = (-37.8136, 144.9631)
REQUIRED = ["sold_date", "suburb", "price", "property_type"]
STOPWORDS = frozenset("""a about above after again all also am an and any are as at be because been before being below
between both but by can did do does doing down during each few for from further had has have having he her here hers
him his how i if in into is it its just me more most my no nor not now of off on once only or other our out over own
same she should so some such than that the their them then there these they this those through to too under until up
very was we were what when where which while who whom why will with you your yours""".split())


def parse_number(s: pd.Series) -> pd.Series:
    """readr::parse_number equivalent: first numeric run, commas dropped ("$1,200,000" -> 1200000)."""
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    ext = s.astype("string").str.extract(r"(-?\d[\d,]*\.?\d*|-?\.\d+)", expand=False)
    return pd.to_numeric(ext.str.replace(",", "", regex=False), errors="coerce").astype(float)


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [re.sub(r"[ \-]", "_", c.lower()) for c in df.columns]
    return df


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Normalise names/types: dates, numeric price/land size, title-case suburb, lower-case type."""
    df = clean_columns(raw)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required column(s): {missing}. Found: {list(df.columns)}")
    df["sold_date"] = pd.to_datetime(df["sold_date"], errors="coerce", format="mixed")
    df["price"] = parse_number(df["price"])
    for c in ("land_size", "bedrooms", "bathrooms", "parking", "distance", "latitude", "longitude"):
        if c in df.columns:
            df[c] = parse_number(df[c])
    df["suburb"] = df["suburb"].astype("string").str.strip().str.title()
    df["property_type"] = df["property_type"].astype("string").str.strip().str.lower()
    df = df.dropna(subset=["sold_date", "suburb"])
    df = df[df["price"].notna() & (df["price"] > 0)].copy()
    if "distance" not in df.columns and {"latitude", "longitude"} <= set(df.columns):
        df["distance"] = haversine_km(df["latitude"], df["longitude"], *CBD)
    df["year"] = df["sold_date"].dt.year
    df["month"] = df["sold_date"].dt.month
    return df.reset_index(drop=True)


def haversine_km(lat, lon, lat0, lon0):
    lat, lon = np.radians(lat.astype(float)), np.radians(lon.astype(float))
    a = np.sin((lat - np.radians(lat0)) / 2) ** 2 + np.cos(lat) * np.cos(np.radians(lat0)) * \
        np.sin((lon - np.radians(lon0)) / 2) ** 2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(a))


# ---- Task_C.R: monthly transactions of top-3 suburbs (+ Toorak) in one year -------------------
def top_suburbs(df: pd.DataFrame, n: int = 3, always: str | None = "Toorak") -> list[str]:
    top = df["suburb"].value_counts().head(n).index.tolist()
    if always and always not in top:
        top.append(always)
    return top


def monthly_counts(df: pd.DataFrame, suburbs: list[str], year: int) -> pd.DataFrame:
    d = df[df.suburb.isin(suburbs) & (df.year == year)]
    return d.groupby(["suburb", "month"]).size().rename("n").reset_index()


# ---- Task_C_2.R: keyword vs. price --------------------------------------------------------------
def keyword_prices(df: pd.DataFrame, frac: float = 0.10, seed: int = 123, min_count: int = 10) -> pd.DataFrame:
    """Average price per description word. Tokenisation approximates tidytext + stopwords."""
    if "description" not in df.columns:
        raise ValueError("No 'description' column")
    s = df.dropna(subset=["description", "price"]).sample(frac=frac, random_state=seed).reset_index(drop=True)
    words = s["description"].astype(str).str.lower().str.findall(r"[a-z0-9']+")
    ex = pd.DataFrame({"word": words, "price": s["price"]}).explode("word").dropna()
    ex = ex[~ex.word.isin(STOPWORDS) & ~ex.word.str.fullmatch(r"\d+") &
            ~ex.word.str.fullmatch(r"\d{0,2}(am|pm)") & ex.word.str.contains("[a-z]") & (ex.word.str.len() > 2)]
    out = ex.groupby("word")["price"].agg(avg_price="mean", count="size").reset_index()
    return out[out["count"] >= min_count].sort_values("avg_price", ascending=False).reset_index(drop=True)


# ---- Task_C_3.R: price vs land-size correlation -------------------------------------------------
def price_landsize_correlation(df: pd.DataFrame, suburbs: list[str]) -> pd.DataFrame:
    d = df[df.suburb.isin(suburbs) & df.property_type.isin(VALID_TYPES) & (df.land_size > 0)]
    r = d.groupby(["suburb", "property_type"]).apply(
        lambda g: g["price"].corr(g["land_size"]) if len(g) > 1 else np.nan, include_groups=False)
    return r.rename("correlation").reset_index()


# ---- Task_C_4.R: biggest capital gains held <= 5 years ------------------------------------------
def capital_gains(df: pd.DataFrame, max_years: float = 5, n: int = 5) -> pd.DataFrame:
    if "full_address" not in df.columns:
        raise ValueError("No 'full_address' column")
    d = df.dropna(subset=["full_address"]).sort_values(["full_address", "sold_date"], kind="stable")
    g = d.groupby("full_address").agg(first_price=("price", "first"), last_price=("price", "last"),
                                      first_date=("sold_date", "first"), last_date=("sold_date", "last"))
    g["duration_years"] = (g.last_date - g.first_date).dt.days / 365
    g["capital_gain"] = g.last_price - g.first_price
    g = g[(g.duration_years <= max_years) & (g.capital_gain > 0)]
    return g.sort_values("capital_gain", ascending=False).head(n).reset_index()


# ---- Task_C_5.R: most volatile suburb/type monthly medians --------------------------------------
def volatility(df: pd.DataFrame, year: int, n: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = df[df.property_type.isin(VALID_TYPES) & (df.year == year)]
    med = d.groupby(["suburb", "property_type", "month"])["price"].median().rename("median_price").reset_index()
    vol = med.groupby(["suburb", "property_type"])["median_price"].std().rename("price_sd").reset_index()
    return vol.sort_values("price_sd", ascending=False).head(n).reset_index(drop=True), med


# ---- Task_C_6.R: per-suburb linear trend forecast -----------------------------------------------
def forecast_price(df: pd.DataFrame, suburbs: list[str], target_year: int = 2025, target_month: int = 9,
                   bedrooms: int = 4, bathrooms: int = 2, min_months: int = 12) -> pd.DataFrame:
    d = df[(df.property_type == "house") & (df.bedrooms == bedrooms) & (df.bathrooms == bathrooms)
           & df.suburb.isin(suburbs)]
    m = d.groupby(["suburb", "year", "month"])["price"].mean().rename("avg_price").reset_index()
    m["time_index"] = (m.year - m.year.min()) * 12 + m.month
    rows = []
    for sub, g in m.groupby("suburb"):
        if len(g) < min_months:
            continue
        slope, icpt = np.polyfit(g.time_index, g.avg_price, 1)
        idx = (target_year - g.year.min()) * 12 + target_month
        rows.append({"suburb": sub, "predicted_price": round(slope * idx + icpt)})
    return pd.DataFrame(rows, columns=["suburb", "predicted_price"])


# ---- app helpers --------------------------------------------------------------------------------
def suburb_table(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("suburb").agg(sales=("price", "size"), median_price=("price", "median"),
                                 mean_price=("price", "mean"), p25=("price", lambda x: x.quantile(.25)),
                                 p75=("price", lambda x: x.quantile(.75)))
    if "distance" in df.columns:
        g["median_distance_km"] = df.groupby("suburb")["distance"].median()
    if "land_size" in df.columns:
        g["median_land_size"] = df.groupby("suburb")["land_size"].median()
    return g.sort_values("sales", ascending=False).reset_index()


def monthly_median(df: pd.DataFrame) -> pd.DataFrame:
    return (df.assign(period=df.sold_date.dt.to_period("M").dt.to_timestamp())
              .groupby("period")["price"].agg(median="median", sales="size").reset_index())


def comparables(df: pd.DataFrame, row: dict, k: int = 6) -> pd.DataFrame:
    """k most similar past sales: same property type, ranked by a weighted gap in bedrooms, bathrooms,
    log land size, distance to CBD, with a penalty for a different suburb. Missing values count as neutral."""
    d = df[df["property_type"] == row.get("property_type")].copy()
    if d.empty:
        return d
    cost = pd.Series(0.0, index=d.index)
    for col, w in (("bedrooms", 1.0), ("bathrooms", 0.5), ("distance", 0.15)):
        if col in d.columns and pd.notna(row.get(col)):
            cost += w * (d[col] - row[col]).abs().fillna(w * 2)
    if "land_size" in d.columns and pd.notna(row.get("land_size")) and row["land_size"] > 0:
        cost += 1.5 * (np.log(d["land_size"]) - np.log(row["land_size"])).abs().fillna(1.0)
    cost += np.where(d["suburb"] == row.get("suburb"), 0.0, 3.0)
    d["similarity_cost"] = cost.round(2)
    cols = [c for c in ("full_address", "suburb", "sold_date", "price", "bedrooms", "bathrooms", "land_size",
                        "distance", "similarity_cost") if c in d.columns]
    return d.nsmallest(k, "similarity_cost")[cols].reset_index(drop=True)
