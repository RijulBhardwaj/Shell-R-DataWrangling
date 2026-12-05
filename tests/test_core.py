import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import dialogue  # noqa: E402
import estimator  # noqa: E402
import property as prop  # noqa: E402
from demo_data import make_demo  # noqa: E402


def test_parse_number_matches_readr():
    s = pd.Series(["$1,200,000", "850000", "abc", None, "2.5m"])
    out = prop.parse_number(s)
    assert out[0] == 1_200_000 and out[1] == 850_000 and pd.isna(out[2]) and pd.isna(out[3]) and out[4] == 2.5


def test_clean_ok():
    raw = pd.DataFrame({"Sold Date": ["2022-03-01", "bad", "2022-04-01"], "Suburb": [" toorak", "x", None],
                        "Price": ["$1,000,000", "5", "7"], "Property Type": ["House", "unit", "unit"]})
    df = prop.clean(raw)
    assert list(df.suburb) == ["Toorak"] and df.price.iloc[0] == 1_000_000 and df.property_type.iloc[0] == "house"


def test_clean_missing_required():
    with pytest.raises(ValueError):
        prop.clean(pd.DataFrame({"a": [1]}))


def test_top_suburbs_adds_toorak_and_counts():
    df = prop.clean(make_demo(500))
    top = prop.top_suburbs(df, 3)
    assert "Toorak" in top
    mc = prop.monthly_counts(df, top, 2022)
    assert mc.n.sum() == len(df[df.suburb.isin(top) & (df.year == 2022)])


def test_capital_gains_known_case():
    df = pd.DataFrame({"full_address": ["a", "a", "b", "b"],
                       "sold_date": pd.to_datetime(["2020-01-01", "2022-01-01", "2010-01-01", "2020-01-01"]),
                       "price": [100.0, 300.0, 100.0, 900.0]})
    g = prop.capital_gains(df)
    assert list(g.full_address) == ["a"] and g.capital_gain.iloc[0] == 200  # b exceeds 5 years


def test_volatility_and_forecast():
    df = prop.clean(make_demo(4000))
    vol, med = prop.volatility(df, 2022)
    assert len(vol) == 5 and vol.price_sd.is_monotonic_decreasing
    fc = prop.forecast_price(df, list(df.suburb.unique()), 2025, 9, bedrooms=3, bathrooms=1, min_months=6)
    assert fc.predicted_price.notna().all()


def test_correlation_perfect():
    df = pd.DataFrame({"suburb": ["A"] * 3, "property_type": ["house"] * 3, "price": [1., 2., 3.],
                       "land_size": [10., 20., 30.]})
    assert prop.price_landsize_correlation(df, ["A"]).correlation.iloc[0] == pytest.approx(1.0)


def test_estimator_beats_baseline_and_assess():
    df = prop.clean(make_demo(2000))
    est = estimator.train(df)
    assert est.mae < est.baseline_mae and est.r2 > 0.5
    row = dict(suburb="Toorak", property_type="house", bedrooms=4, bathrooms=2, land_size=600,
               distance=6, sale_time=2024.0)
    e = est.predict(row)
    assert est.assess(row, e * 1.5)["verdict"] == "over-priced"
    assert est.assess(row, e * 0.5)["verdict"] == "under-priced"
    assert est.assess(row, e)["verdict"] == "about fair"


def test_dialogue_features_and_r_filter():
    u = pd.DataFrame({"Dialogue_ID": [1, 1, 1], "Timestamp": ["2025-01-01 00:00:00", "2025-01-01 00:00:10",
                                                              "2025-01-01 00:01:00"],
                      "Utterance_text": ["hello there", "hi, how can I help", "thanks a lot"],
                      "Interlocutor": ["Student", "Chatbot", "Student"]})
    f = dialogue.engineer_features(u).iloc[0]
    assert f.num_turns == 3 and f.student_turns == 2 and f.bot_turns == 1
    assert f.avg_student_utter_len == pytest.approx((11 + 12) / 2) and f.total_word_count == 10
    assert f.dialogue_duration == 60


def test_dialogue_run_shapes():
    r = dialogue.run_comparison(r_filter=False)
    assert r["n_train"] == 303 and r["n_val"] == 65
    assert r["results"].accuracy.between(0, 1).all()
    rf = dialogue.run_comparison(r_filter=True)
    assert rf["n_train"] == 23  # R's duration<1000 filter keeps few dialogues


def _melb_raw(n=400, seed=1):
    import numpy as np
    rng = np.random.default_rng(seed)
    sub = rng.choice(["Abbotsford", "Toorak", "Reservoir"], n)
    base = {"Abbotsford": 1.0e6, "Toorak": 2.4e6, "Reservoir": 6.5e5}
    t = rng.choice(["h", "u", "t"], n)
    beds = rng.integers(1, 5, n)
    price = np.array([base[s] for s in sub]) * (0.6 + 0.2 * beds) * np.where(t == "u", .6, 1)
    return pd.DataFrame({
        "Suburb": sub, "Address": [f"{i} Test St" for i in range(n)], "Rooms": beds, "Type": t,
        "Price": price.round(-3), "Method": "S", "SellerG": "x",
        "Date": [f"{rng.integers(1, 28)}/{rng.integers(1, 13)}/2016" for _ in range(n)],
        "Distance": rng.uniform(2, 20, n).round(1), "Postcode": 3000, "Bedroom2": beds,
        "Bathroom": rng.integers(1, 3, n), "Car": rng.integers(0, 3, n), "Landsize": rng.integers(0, 700, n),
        "BuildingArea": rng.integers(0, 200, n), "YearBuilt": rng.integers(1890, 2015, n),
        "CouncilArea": "c", "Lattitude": -37.8 + rng.normal(0, .05, n), "Longtitude": 145 + rng.normal(0, .05, n),
        "Regionname": "r", "Propertycount": 1})


def test_map_melb_schema():
    import realdata
    d = prop.clean(realdata.map_melb(_melb_raw()))
    assert set(d.property_type) <= {"house", "unit", "townhouse"}
    assert d.sold_date.dt.year.eq(2016).all() and d.land_size.dropna().gt(0).all()
    assert {"bedrooms", "bathrooms", "parking", "latitude", "longitude", "building_area"} <= set(d.columns)


def test_fetch_uses_cache_and_reports_errors(tmp_path, monkeypatch):
    import realdata
    c = tmp_path / "m.csv"
    _melb_raw().to_csv(c, index=False)
    assert realdata.fetch(c) == c  # cached: no network
    monkeypatch.setattr(realdata.requests, "get",
                        lambda *a, **k: (_ for _ in ()).throw(realdata.requests.ConnectionError("down")))
    with pytest.raises(RuntimeError, match="Could not download"):
        realdata.fetch(tmp_path / "missing.csv")


def test_interval_calibrated_and_ordered():
    import realdata
    df = prop.clean(realdata.map_melb(_melb_raw(1500)))
    est = estimator.train(df)
    assert est.mae < est.baseline_mae and est.suburb_baseline_mae < est.baseline_mae
    assert 0.65 < est.coverage < 0.95
    row = dict(suburb="Toorak", property_type="house", bedrooms=3, bathrooms=1, land_size=300, distance=8,
               parking=1, sale_time=2016.5, latitude=-37.8, longitude=145.0)
    lo, mid, hi = est.predict_interval(row)
    assert lo < mid < hi
    r = est.assess(row, hi * 1.5)
    assert r["verdict"] == "over-priced" and r["outside_interval"]


def test_comparables_same_type_and_prefers_suburb():
    df = prop.clean(make_demo(800))
    row = dict(suburb="Toorak", property_type="house", bedrooms=4, bathrooms=2, land_size=600, distance=6)
    c = prop.comparables(df, row, k=5)
    assert len(c) == 5 and c.similarity_cost.is_monotonic_increasing
    assert (c.suburb == "Toorak").all()
