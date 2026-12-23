"""Historical SBA loan simulation. Run after cleaning with python scripts/model.py."""
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/model"
FEATURES = ["industry3", "BusinessType", "startup", "log_jobs"]
CATEGORIES = FEATURES[:3]
VALIDATION = "2014-10-01"
TEST = "2017-10-01"
GOOD_CAP = 0.02
FLAG_CAP = 0.10


def read_data():
    columns = ["loan_row_id", "ApprovalDate", "PaidInFullDate", "ChargeOffDate",
               "default_flag", "GrossChargeOffAmount", "BusinessType", "BusinessAge",
               "NaicsCode", "JobsSupported"]
    chunks = pd.read_csv(ROOT / "data/processed/loans_clean.csv", usecols=columns,
                         dtype={"NaicsCode": "string"}, chunksize=50_000)
    data = pd.concat(chunks, ignore_index=True)
    data["industry3"] = data.NaicsCode.str[:3].fillna("Unknown")
    data["startup"] = data.BusinessAge.eq("Startup, Loan Funds will Open Business").astype(int)
    data["log_jobs"] = np.log1p(data.JobsSupported)
    data["loss_cents"] = (data.GrossChargeOffAmount * 100).round().astype("int64")
    approval = pd.to_datetime(data.ApprovalDate)
    outcome = pd.to_datetime(data.ChargeOffDate.fillna(data.PaidInFullDate))
    if not (outcome >= approval).all() or data[FEATURES].isna().any().any():
        raise ValueError("Check the cleaned data and outcome dates")
    data["split"] = np.select([
        (approval < VALIDATION) & (outcome < VALIDATION),
        (approval >= VALIDATION) & (approval < TEST) & (outcome < TEST),
        approval >= TEST,
    ], ["train", "validation", "test"], default="outcome_not_yet_known")
    return data


def models():
    linear = ColumnTransformer([("category", OneHotEncoder(handle_unknown="ignore"), CATEGORIES)],
                               remainder="passthrough")
    tree = ColumnTransformer([("category", OrdinalEncoder(handle_unknown="use_encoded_value",
                                                        unknown_value=-1), CATEGORIES)],
                             remainder="passthrough")
    return {
        "logistic": make_pipeline(linear, LogisticRegression(max_iter=1000)),
        "boosted_trees": make_pipeline(tree, HistGradientBoostingClassifier(
            categorical_features=[0, 1, 2], max_iter=80, max_leaf_nodes=12, min_samples_leaf=150,
            learning_rate=.06, l2_regularization=3, early_stopping=False, random_state=42)),
    }


def evaluate(frame, scores, cutoff):
    actual = frame.default_flag
    flagged = scores >= cutoff
    tn, fp, fn, tp = confusion_matrix(actual, flagged, labels=[0, 1]).ravel()
    return dict(cutoff=cutoff, flagged=int(flagged.sum()), flag_share=flagged.mean(),
                roc_auc=roc_auc_score(actual, scores),
                precision=precision_score(actual, flagged, zero_division=0),
                recall=recall_score(actual, flagged, zero_division=0),
                tn=tn, fp=fp, fn=fn, tp=tp, good_reject_share=fp/(fp+tn),
                gross_loss_avoided_usd=frame.loc[flagged, "loss_cents"].sum()/100)


def thresholds(validation, scores):
    # Keep equal scores together. Select boundaries using validation only.
    table = pd.DataFrame({"score": scores, "good": 1-validation.default_flag.to_numpy()})
    groups = table.groupby("score").good.agg(["size", "sum"]).sort_index(ascending=False)
    good_share = groups["sum"].cumsum() / table.good.sum()
    flag_share = groups["size"].cumsum() / len(table)
    reject = groups.index[(good_share <= GOOD_CAP) & (flag_share <= FLAG_CAP)]
    review = groups.index[flag_share <= FLAG_CAP]
    if reject.empty or review.empty or reject.min() <= review.min():
        raise ValueError("No distinct validation bands within policy limits")
    return float(review.min()), float(reject.min())


def run():
    REPORT.mkdir(parents=True, exist_ok=True)
    (ROOT / "models").mkdir(exist_ok=True)
    data = read_data()
    counts = data.groupby("split").default_flag.agg(["size", "sum"])
    counts.columns = ["loans", "defaults"]
    counts.to_csv(REPORT / "split_counts.csv")
    train = data[data.split == "train"]
    validation = data[data.split == "validation"]
    test = data[data.split == "test"]
    print(counts)
    fitted = models()
    metrics = []
    boundaries = {}
    for name, model in fitted.items():
        model.fit(train[FEATURES], train.default_flag)
        scores = model.predict_proba(validation[FEATURES])[:, 1]
        review, reject = thresholds(validation, scores)
        boundaries[name] = (review, reject)
        metrics.append(dict(model=name, split="validation", review_from=review,
                            **evaluate(validation, scores, reject)))
    winner = max(metrics, key=lambda row: row["roc_auc"])["model"]
    comparisons = []
    for name, model in fitted.items():
        review, reject = boundaries[name]
        scores = model.predict_proba(test[FEATURES])[:, 1]
        metrics.append(dict(model=name, split="test", review_from=review,
                            **evaluate(test, scores, reject)))
        if name != winner:
            continue
        for cutoff in sorted({.05, .10, .15, .20, .30, .50, review, reject}):
            comparisons.append(evaluate(test, scores, cutoff))
        result = test[["loan_row_id", "default_flag", "loss_cents"]].copy()
        result["risk_score"] = scores
        result["band"] = np.select([scores >= reject, scores >= review],
                                   ["Reject", "Review"], default="Approve")
        result.to_csv(ROOT / "data/processed/test_scores.csv", index=False)
        bands = result.groupby("band").agg(loans=("default_flag", "size"),
                                            defaults=("default_flag", "sum"),
                                            gross_loss_usd=("loss_cents", "sum"))
        bands["gross_loss_usd"] /= 100
        bands["repaid"] = bands.loans - bands.defaults
        bands["default_pct"] = 100 * bands.defaults / bands.loans
        bands.to_csv(REPORT / "bands.csv")
        print("Validation winner:", winner)
        print(bands.to_string())
    pd.DataFrame(metrics).to_csv(REPORT / "metrics.csv", index=False)
    pd.DataFrame(comparisons).to_csv(REPORT / "cutoffs.csv", index=False)
    joblib.dump(dict(models=fitted, winner=winner, boundaries=boundaries, features=FEATURES),
                ROOT / "models/loan_models.joblib")
    print(pd.DataFrame(metrics).to_string(index=False))


if __name__ == "__main__":
    os.environ.setdefault("LOKY_MAX_CPU_COUNT", "2")
    with threadpool_limits(limits=2):
        run()
