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
