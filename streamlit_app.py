"""Melbourne Property Explorer + chatbot-usefulness analysis (port of the R coursework)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import dialogue
import estimator
import property as prop
import realdata
from demo_data import make_demo

ROOT = Path(__file__).parent
st.set_page_config(page_title="Melbourne Property Explorer", page_icon=":house:", layout="wide")


@st.cache_data(show_spinner=False)
def load_property(source: str, payload: bytes | None) -> pd.DataFrame:
    if source == "real":
        raw = realdata.load_real()
    elif source == "demo":
        raw = make_demo()
    elif source == "upload":
        import io
        raw = pd.read_csv(io.BytesIO(payload), low_memory=False)
    else:
        raw = pd.read_csv(ROOT / "property_transaction_victoria.csv", low_memory=False)
    return prop.clean(raw)


@st.cache_resource(show_spinner="Training gradient boosting model...")
def get_estimator(source: str, key: int, _df: pd.DataFrame):
    return estimator.train(_df)


@st.cache_resource(show_spinner="Fitting models on the dialogue data...")
def get_dialogue(r_filter: bool):
    return dialogue.run_comparison(ROOT, r_filter=r_filter)


COVERAGE_PCT = int(estimator.COVERAGE * 100)


def fmt_money(v: float) -> str:
    return f"${v:,.0f}"


# ------------------------------------------------------------------ property page
REAL = "Real Melbourne sales 2016-17 (downloaded, cached)"


def property_page() -> None:
    st.title("Melbourne Property Explorer")
    st.caption("Buyer / renter tool built from the Task C wrangling in this repo's R scripts, ported to pandas.")
    local = ROOT / "property_transaction_victoria.csv"
    choices = [REAL] + (["Local file property_transaction_victoria.csv"] if local.exists() else []) + \
              ["Upload CSV", "Synthetic demo data"]
    src = st.sidebar.radio("Property data", choices, key="data_src")
    payload, source = None, "demo"
    if src == REAL:
        source = "real"
    elif src.startswith("Local"):
        source = "local"
    elif src == "Upload CSV":
        up = st.sidebar.file_uploader("Property CSV", type="csv")
        if up is None:
            st.info("The course's property CSV is not in this repository (it was shared via a private OneDrive "
                    "link). Upload it here, or place it at `property_transaction_victoria.csv` in the repo "
                    "root, or switch to the synthetic demo in the sidebar.\n\n"
                    "Expected columns (case/spacing-insensitive): `sold_date`, `suburb`, `price`, "
                    "`property_type` (required); `bedrooms`, `bathrooms`, `land_size`, `latitude`, `longitude` "
                    "or `distance` (km to CBD), `parking`, `full_address`, `description` (optional).")
            return
        source, payload = "upload", up.getvalue()
    try:
        df = load_property(source, payload)
    except Exception as e:  # noqa: BLE001 - show any download/parsing problem to the user
        st.error(f"Could not read the property data: {e}. Try 'Upload CSV' or the synthetic demo.")
        return
    if source == "real":
        st.caption("Data: 13,580 real Melbourne sales, Jan 2016 - Sep 2017 (Kaggle 'Melbourne Housing Snapshot' "
                   "by Tony Pino, scraped from Domain; CC BY-NC-SA 4.0, non-commercial use). Downloaded at "
                   "runtime, not stored in this repo. Prices are 2016-17 levels, not today's market.")
    if source == "demo":
        st.warning("SYNTHETIC DEMO DATA: randomly generated listings, not real sales. Every number below, "
                   "including the estimator's MAE and R2, describes this fake data only.")
    if df.empty:
        st.error("No usable rows after cleaning.")
        return

    # sidebar filters
    sb = st.sidebar
    sb.header("Filters")
    subs = sb.multiselect("Suburb", sorted(df.suburb.unique()))
    types = sb.multiselect("Property type", sorted(df.property_type.dropna().unique()))
    f = df
    if subs:
        f = f[f.suburb.isin(subs)]
    if types:
        f = f[f.property_type.isin(types)]
    if "bedrooms" in f.columns and f.bedrooms.notna().any():
        lo, hi = int(f.bedrooms.min()), int(f.bedrooms.max())
        if lo < hi:
            r = sb.slider("Bedrooms", lo, hi, (lo, hi))
            f = f[f.bedrooms.between(*r) | f.bedrooms.isna()]
    plo, phi = int(df.price.quantile(.01)), int(df.price.quantile(.99))
    pr = sb.slider("Price ($)", plo, phi, (plo, phi), step=max((phi - plo) // 100, 1000))
    f = f[f.price.between(*pr)]
    if "distance" in f.columns and f.distance.notna().any():
        dmax = float(f.distance.max())
        dr = sb.slider("Distance to CBD (km)", 0.0, round(dmax + 0.5, 1), (0.0, round(dmax + 0.5, 1)))
        f = f[f.distance.between(*dr)]

    t1, t2, t3, t4 = st.tabs(["Explore", "Compare suburbs", "Price estimator", "Coursework questions (Task C)"])
    with t1:
        c = st.columns(4)
        c[0].metric("Sales matching filters", f"{len(f):,}")
        if len(f):
            c[1].metric("Median price", fmt_money(f.price.median()))
            c[2].metric("25th - 75th pct", f"{fmt_money(f.price.quantile(.25))} - {fmt_money(f.price.quantile(.75))}")
            c[3].metric("Date range", f"{f.sold_date.min():%b %Y} - {f.sold_date.max():%b %Y}")
        if f.empty:
            st.warning("No sales match these filters.")
        else:
            left, right = st.columns(2)
            left.plotly_chart(px.histogram(f, x="price", color="property_type", nbins=50, marginal="box",
                                           title="Price distribution (filtered sales)"), width="stretch")
            mm = prop.monthly_median(f)
            right.plotly_chart(px.line(mm, x="period", y="median", markers=True,
                                       title="Median sale price by month (filtered sales)"), width="stretch")
            if {"latitude", "longitude"} <= set(f.columns):
                m = f.dropna(subset=["latitude", "longitude"])
                m = m.sample(min(len(m), 3000), random_state=0)
                fig = px.scatter_map(m, lat="latitude", lon="longitude", color="price", zoom=9,
                                     hover_name="suburb", hover_data=["price", "property_type"],
                                     title=f"Map ({len(m):,} of the filtered sales)",
                                     color_continuous_scale="Viridis", height=500)
                st.plotly_chart(fig, width="stretch")
            else:
                st.caption("No latitude/longitude columns in this dataset, so no map is shown.")
    with t2:
        if f.empty:
            st.warning("No sales match these filters.")
        else:
            tbl = prop.suburb_table(f)
            st.dataframe(tbl, hide_index=True, width="stretch", column_config={
                c: st.column_config.NumberColumn(format="$%d") for c in ("median_price", "mean_price", "p25", "p75")})
            top = tbl.head(15)
            st.plotly_chart(px.bar(top, x="suburb", y="median_price",
                                   title="Median price, 15 suburbs with most filtered sales"), width="stretch")
    with t3:
        estimator_tab(df, source)
    with t4:
        coursework_tab(df)


def estimator_tab(df: pd.DataFrame, source: str) -> None:
    try:
        est = get_estimator(source, len(df), df)
    except ValueError as e:
        st.error(str(e))
        return
    st.subheader("Gradient-boosting price estimator")
    st.caption(f"Trained on a random {est.n_train:,}-sale split of the loaded data; metrics are on the "
               f"held-out {est.n_test:,} sales. Features: {', '.join(est.features)}.")
    c = st.columns(5)
    c[0].metric("Held-out MAE", fmt_money(est.mae))
    c[1].metric("Held-out R2", f"{est.r2:.3f}")
    c[2].metric("Median abs % error", f"{est.median_ape * 100:.1f}%")
    c[3].metric("MAE: predict overall median", fmt_money(est.baseline_mae))
    c[4].metric("MAE: suburb+type median", fmt_money(est.suburb_baseline_mae))
    st.caption(f"The {COVERAGE_PCT}% price range below is conformalised quantile regression; on the held-out "
               f"sales it contained the true price {est.coverage * 100:.1f}% of the time.")
    with st.form("estimate"):
        a, b, c3 = st.columns(3)
        suburb = a.selectbox("Suburb", sorted(df.suburb.unique()))
        ptype = b.selectbox("Type", sorted(df.property_type.dropna().unique()))
        when = c3.date_input("Sale date", value=df.sold_date.max().date())
        row = {"suburb": suburb, "property_type": ptype,
               "sale_time": when.year + (when.timetuple().tm_yday - 1) / 365.25}
        a, b, c3 = st.columns(3)
        if "bedrooms" in est.features:
            row["bedrooms"] = a.number_input("Bedrooms", 0, 12, 3)
        if "bathrooms" in est.features:
            row["bathrooms"] = b.number_input("Bathrooms", 0, 8, 2)
        if "parking" in est.features:
            row["parking"] = c3.number_input("Parking", 0, 8, 1)
        a, b, c3 = st.columns(3)
        if "land_size" in est.features:
            row["land_size"] = a.number_input("Land size (m2)", 0.0, 100000.0, 400.0)
        if "distance" in est.features:
            known = df[df.suburb == suburb]["distance"].median()
            row["distance"] = b.number_input("Distance to CBD (km)", 0.0, 500.0,
                                             float(known) if pd.notna(known) else 10.0)
        asking = c3.number_input("Asking price ($, optional)", 0, 100_000_000, 0, step=10_000)
        ok = st.form_submit_button("Estimate")
    for extra in ("latitude", "longitude"):  # not asked for: use the suburb's typical location
        if extra in est.features:
            row[extra] = df.loc[df.suburb == suburb, extra].median()
    if ok:
        r = est.assess(row, asking if asking > 0 else est.predict(row))
        st.metric("Model estimate", fmt_money(r["estimate"]),
                  f"asking is {r['diff_pct']:+.1f}% vs estimate" if asking > 0 else None, delta_color="inverse")
        st.write(f"**{COVERAGE_PCT}% price range: {fmt_money(r['low'])} to {fmt_money(r['high'])}**")
        if asking > 0:
            note = " The asking price is outside the range, so it is clearly off the model's view." \
                if r["outside_interval"] else ""
            msg = (f"Verdict: **{r['verdict']}** (within +/-10% counts as about fair). The model's typical "
                   f"error on held-out sales is {r['typical_error_pct']:.1f}%, so treat this as a screening "
                   f"hint, not a valuation.{note}")
            show = {"over-priced": st.error, "under-priced": st.success}.get(r["verdict"], st.info)
            show(msg)
        comps = prop.comparables(df, row)
        if len(comps):
            st.subheader("Comparable past sales")
            st.dataframe(comps, hide_index=True, width="stretch",
                         column_config={"price": st.column_config.NumberColumn(format="$%d")})


def coursework_tab(df: pd.DataFrame) -> None:
    st.caption("Pandas ports of Task_C.R to Task_C_6.R, run on the loaded data.")
    years = sorted(df.year.unique())
    year = st.selectbox("Year for Q1 and Q5", years, index=len(years) - 1)
    with st.expander("Q1: monthly transactions, top-3 suburbs plus Toorak (Task_C.R)", expanded=True):
        mc = prop.monthly_counts(df, prop.top_suburbs(df), year)
        st.plotly_chart(px.line(mc, x="month", y="n", color="suburb", markers=True), width="stretch")
    with st.expander("Q2: highest-priced description keywords (Task_C_2.R)"):
        try:
            st.dataframe(prop.keyword_prices(df).head(10), hide_index=True)
        except ValueError as e:
            st.info(str(e))
    with st.expander("Q3: price vs land-size correlation (Task_C_3.R)"):
        st.dataframe(prop.price_landsize_correlation(df, prop.top_suburbs(df)), hide_index=True)
    with st.expander("Q4: biggest capital gains within 5 years (Task_C_4.R)"):
        try:
            st.dataframe(prop.capital_gains(df), hide_index=True)
        except ValueError as e:
            st.info(str(e))
    with st.expander("Q5: most volatile suburb/type combos (Task_C_5.R)"):
        vol, med = prop.volatility(df, year)
        st.dataframe(vol, hide_index=True)
    with st.expander("Q6: linear-trend forecast, 4-bed 2-bath houses (Task_C_6.R)"):
        ty = st.number_input("Target year", 2000, 2100, 2025)
        out = prop.forecast_price(df, sorted(df.suburb.unique()), int(ty), 9)
        if len(out):
            st.dataframe(out, hide_index=True)
        else:
            st.info("No suburb has 12+ months of 4-bed/2-bath house sales in this data.")


# ------------------------------------------------------------------ dialogue page
def dialogue_page() -> None:
    st.title("Chatbot usefulness (Task D)")
    st.caption("Python port of Task_D_3_DIfferent_Model_Accuracies.R: predict a student's 1-5 usefulness rating "
               "of a study chatbot from simple conversation statistics.")
    faithful = st.toggle("Reproduce the R filter exactly (drops dialogues with duration >= 1000 s)", value=False)
    res = get_dialogue(faithful)
    c = st.columns(3)
    c[0].metric("Training dialogues", res["n_train"])
    c[1].metric("Validation dialogues", res["n_val"])
    c[2].metric("Score levels used", ", ".join(map(str, res["levels"])))
    if faithful:
        st.warning("With the R script's `dialogue_duration < 1000` filter only a handful of dialogues survive "
                   f"(train {res['n_train']}, validation {res['n_val']}), so accuracy below is nearly noise. "
                   "Durations are wall-clock gaps between first and last message (median about a day), "
                   "so the 1000-second cut looks unintended.")
    st.subheader("Validation-set results")
    st.caption(f"Fit on the training split, scored on the {res['n_val']}-dialogue validation split.")
    st.dataframe(res["results"].style.format({"accuracy": "{:.3f}", "MAE (score points)": "{:.3f}"}),
                 hide_index=True)
    st.subheader("5-fold cross-validation (train + validation pooled)")
    st.caption("More stable than a single small split.")
    st.dataframe(res["cv"].style.format({"accuracy": "{:.3f}", "MAE (score points)": "{:.3f}"}), hide_index=True)
    a, b = st.columns(2)
    a.plotly_chart(px.bar(res["importance"].rename("importance").reset_index(), x="index", y="importance",
                          title="Random-forest feature importance (train)").update_xaxes(title=""), width="stretch")
    b.plotly_chart(px.bar(res["spearman"].rename("rho").reset_index(), x="index", y="rho",
                          title="Spearman correlation with score (train)").update_xaxes(title=""), width="stretch")
    st.subheader("Key findings")
    best = res["cv"].iloc[:-1].sort_values("accuracy").iloc[-1]
    base = res["cv"].iloc[-1]
    st.markdown(
        f"- Best model in cross-validation: **{best['model']}**, accuracy {best['accuracy']:.3f} vs "
        f"{base['accuracy']:.3f} for always guessing the most common score "
        f"({'beats' if best['accuracy'] > base['accuracy'] + 0.02 else 'does not clearly beat'} the baseline).\n"
        f"- Most important feature: **{res['importance'].index[0]}**; strongest rank correlation with the "
        f"score: **{res['spearman'].abs().idxmax()}** ({res['spearman'][res['spearman'].abs().idxmax()]:+.2f}).\n"
        "- Takeaway: length and timing statistics carry only weak signal about how useful students found "
        "the chatbot; text content or sentiment would likely be needed.")
    st.subheader("Try a dialogue")
    utter, scores = dialogue.load_split("validation")
    ids = sorted(utter.Dialogue_ID.unique())
    did = st.selectbox("Validation dialogue", ids)
    sub = utter[utter.Dialogue_ID == did]
    pred = dialogue.predict_for_dialogue(res, sub).iloc[0]
    actual = scores.loc[scores.Dialogue_ID == did, "Usefulness_score"]
    st.write(f"Random-forest prediction: **{int(pred.predicted_score)}**" +
             (f"; recorded rating: **{actual.iloc[0]:.0f}**" if len(actual) else ""))
    st.dataframe(sub[["Timestamp", "Interlocutor", "Utterance_text"]].head(12), hide_index=True)


PAGES = {"Melbourne Property Explorer": property_page, "Chatbot usefulness": dialogue_page}
choice = st.sidebar.radio("Page", list(PAGES), key="page")
PAGES[choice]()
