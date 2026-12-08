"""Python port of the Task D analysis (chatbot-usefulness models).

Mirrors Task_D_3_DIfferent_Model_Accuracies.R: per-dialogue features, outlier filter,
log1p + z-score scaling, then random forest / SVM / gradient boosting classifiers
scored by accuracy on the validation split.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).parent
FEATURES = ["num_turns", "student_turns", "avg_student_utter_len",
            "dialogue_duration", "total_word_count"]
LOG_FEATURES = ["avg_student_utter_len", "dialogue_duration", "total_word_count"]


def load_split(split: str, root: Path = ROOT) -> tuple[pd.DataFrame, pd.DataFrame]:
    utter = pd.read_csv(root / f"dialogue_utterance_{split}.csv")
    scores = pd.read_csv(root / f"dialogue_usefulness_{split}.csv")
    return utter, scores


def engineer_features(utter: pd.DataFrame) -> pd.DataFrame:
    """Equivalent of engineer_features() in the R scripts (one row per dialogue)."""
    u = utter.copy()
    u["Timestamp"] = pd.to_datetime(u["Timestamp"])
    text = u["Utterance_text"].fillna("").astype(str)
    u["_len"] = text.str.len()
    u["_words"] = text.str.count(r"\w+")
    is_student = u["Interlocutor"] == "Student"
    g = u.groupby("Dialogue_ID")
    out = pd.DataFrame({
        "num_turns": g.size(),
        "student_turns": is_student.groupby(u["Dialogue_ID"]).sum(),
        "bot_turns": (u["Interlocutor"] == "Chatbot").groupby(u["Dialogue_ID"]).sum(),
        "avg_student_utter_len": u[is_student].groupby("Dialogue_ID")["_len"].mean(),
        "total_word_count": g["_words"].sum(),
        "dialogue_duration": (g["Timestamp"].max() - g["Timestamp"].min()).dt.total_seconds(),
    })
    return out.reset_index()


def prepare(utter: pd.DataFrame, scores: pd.DataFrame, filter_outliers: bool = True) -> pd.DataFrame:
    """Join features with scores, drop NA, drop the R scripts' outliers."""
    df = engineer_features(utter).merge(scores, on="Dialogue_ID", how="inner").dropna()
    if filter_outliers:
        df = df[(df.avg_student_utter_len < 300) & (df.dialogue_duration < 1000)]
    df = df.copy()
    df["Usefulness_score"] = df["Usefulness_score"].astype(int)
    return df.reset_index(drop=True)


def transform(df: pd.DataFrame, scaler: StandardScaler | None = None):
    """log1p on skewed features then z-score. Scaler is fitted on train only."""
    x = df[FEATURES].copy()
    x[LOG_FEATURES] = np.log1p(x[LOG_FEATURES])
    if scaler is None:
        scaler = StandardScaler().fit(x)
    return pd.DataFrame(scaler.transform(x), columns=FEATURES, index=df.index), scaler


def run_comparison(root: Path = ROOT, seed: int = 123, r_filter: bool = False) -> dict:
    """Train RF / SVM / boosting on train, evaluate on validation.

    r_filter=True reproduces the R scripts exactly (drops dialogues with duration >= 1000 s,
    which leaves only ~9% of them because durations are wall-clock gaps, median ~23 h).
    r_filter=False keeps all dialogues (log1p already tames the skew).
    """
    train = prepare(*load_split("train", root), filter_outliers=r_filter)
    val = prepare(*load_split("validation", root), filter_outliers=r_filter)
    levels = sorted(set(train.Usefulness_score) & set(val.Usefulness_score))
    train = train[train.Usefulness_score.isin(levels)].reset_index(drop=True)
    val = val[val.Usefulness_score.isin(levels)].reset_index(drop=True)
    threadpool_limits(limits=1)  # avoid OpenMP oversubscription on small shared hosts
    xtr, scaler = transform(train)
    xva, _ = transform(val, scaler)
    ytr, yva = train.Usefulness_score, val.Usefulness_score

    models = {
        "Random forest (200 trees)": RandomForestClassifier(n_estimators=200, random_state=seed),
        "SVM (RBF)": SVC(kernel="rbf"),
        "Gradient boosting": HistGradientBoostingClassifier(
            learning_rate=0.1, max_depth=5, max_iter=100, random_state=seed),
    }
    rows, preds = [], {}
    for name, m in models.items():
        m.fit(xtr, ytr)
        p = m.predict(xva)
        preds[name] = p
        rows.append({"model": name, "accuracy": accuracy_score(yva, p),
                     "MAE (score points)": mean_absolute_error(yva, p)})
    majority = ytr.mode()[0]
    rows.append({"model": f"Baseline: always predict {majority}",
                 "accuracy": accuracy_score(yva, np.full(len(yva), majority)),
                 "MAE (score points)": mean_absolute_error(yva, np.full(len(yva), majority))})
    rf = models["Random forest (200 trees)"]
    importance = pd.Series(rf.feature_importances_, index=FEATURES).sort_values(ascending=False)
    corr = train[FEATURES + ["Usefulness_score"]].corr(method="spearman")["Usefulness_score"].drop(
        "Usefulness_score")
    return {
        "results": pd.DataFrame(rows),
        "importance": importance,
        "spearman": corr.sort_values(),
        "cv": cross_validate_all(pd.concat([train, val], ignore_index=True), seed),
        "n_train": len(train), "n_val": len(val), "levels": levels,
        "train": train, "val": val, "model": rf, "scaler": scaler,
        "train_class_counts": train.Usefulness_score.value_counts().sort_index(),
    }


def cross_validate_all(df: pd.DataFrame, seed: int = 123) -> pd.DataFrame:
    """5-fold CV accuracy/MAE on train+validation (more stable than the tiny split)."""
    from sklearn.model_selection import KFold, cross_val_predict
    from sklearn.pipeline import make_pipeline
    x = df[FEATURES].copy()
    x[LOG_FEATURES] = np.log1p(x[LOG_FEATURES])
    y = df.Usefulness_score
    cv = KFold(5, shuffle=True, random_state=seed)
    cands = {
        "Random forest (200 trees)": RandomForestClassifier(n_estimators=200, random_state=seed),
        "SVM (RBF)": make_pipeline(StandardScaler(), SVC()),
        "Gradient boosting": HistGradientBoostingClassifier(max_depth=5, max_iter=100, random_state=seed),
    }
    rows = []
    for name, m in cands.items():
        p = cross_val_predict(m, x, y, cv=cv)
        rows.append({"model": name, "accuracy": accuracy_score(y, p),
                     "MAE (score points)": mean_absolute_error(y, p)})
    maj = np.full(len(y), y.mode()[0])
    rows.append({"model": f"Baseline: always predict {y.mode()[0]}", "accuracy": accuracy_score(y, maj),
                 "MAE (score points)": mean_absolute_error(y, maj)})
    return pd.DataFrame(rows)


def predict_for_dialogue(res: dict, utter: pd.DataFrame) -> pd.DataFrame:
    """Predict usefulness for utterance rows of one or more dialogues (no outlier filter)."""
    feats = engineer_features(utter)
    x, _ = transform(feats, res["scaler"])
    feats["predicted_score"] = res["model"].predict(x)
    return feats
