"""Real Melbourne sales: runtime download (with on-disk cache) and mapping to the app schema.

Source: the Kaggle "Melbourne Housing Snapshot" (melb_data.csv, 13,580 sales, Jan 2016 - Sep 2017, scraped
from Domain by Tony Pino). A copy is hosted in a Hugging Face repo whose card says MIT; the original Kaggle
licence is CC BY-NC-SA 4.0 (non-commercial, share-alike). Because that is not clearly redistributable, the CSV
is NOT committed; it is downloaded on demand and cached.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pandas as pd
import requests

URL = "https://huggingface.co/KalsusEvening/Melbourne_Housing_Regression/resolve/main/melb_data.csv"
CACHE = Path(os.environ.get("MELB_CACHE_DIR", tempfile.gettempdir())) / "melb_data.csv"
TYPE_MAP = {"h": "house", "u": "unit", "t": "townhouse"}
RENAME = {"Date": "sold_date", "Suburb": "suburb", "Price": "price", "Distance": "distance",
          "Bedroom2": "bedrooms", "Bathroom": "bathrooms", "Car": "parking", "Landsize": "land_size",
          "BuildingArea": "building_area", "YearBuilt": "year_built", "Lattitude": "latitude",
          "Longtitude": "longitude", "Address": "full_address", "Regionname": "region"}


def fetch(cache: Path = CACHE, url: str = URL, timeout: int = 30) -> Path:
    """Return the cached CSV path, downloading it first if needed. Raises RuntimeError with a clear message."""
    if cache.exists() and cache.stat().st_size > 1_000:
        return cache
    try:
        r = requests.get(url, timeout=timeout)
        r.raise_for_status()
    except requests.RequestException as e:
        raise RuntimeError(f"Could not download the Melbourne housing CSV from {url}: {e}") from e
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(r.content)
    return cache


def map_melb(raw: pd.DataFrame) -> pd.DataFrame:
    """Map melb_data.csv columns to the app schema (input to property.clean)."""
    d = raw.rename(columns=RENAME).copy()
    d["sold_date"] = pd.to_datetime(d["sold_date"], format="%d/%m/%Y", errors="coerce")
    d["property_type"] = d["Type"].map(TYPE_MAP).fillna("other")
    d["land_size"] = d["land_size"].where(d["land_size"] > 0)  # 0 means "not recorded"
    d["building_area"] = d["building_area"].where(d["building_area"] > 0)
    d["year_built"] = d["year_built"].where(d["year_built"] > 1700)
    return d.drop(columns=["Type"])


def load_real(cache: Path = CACHE) -> pd.DataFrame:
    return map_melb(pd.read_csv(fetch(cache), low_memory=False))
