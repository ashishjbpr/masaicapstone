from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split

from src.data import report


def design(d):
    d = pd.get_dummies(d, columns=["segment", "distance_band"], dtype=int)
    return d.drop(
        columns=[
            "order_id",
            "customer_id",
            "refund_requested",
            "order_date",
            "membership_level",
            "city",
        ],
        errors="ignore",
    ).astype(float)


def split():
    d = pd.read_csv("data/processed/orders_model.csv")
    return train_test_split(
        design(d),
        d.refund_requested,
        test_size=0.2,
        stratify=d.refund_requested,
        random_state=42,
    )


CV = StratifiedKFold(5, shuffle=True, random_state=42)

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def logistic(penalty="l2"):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(solver="liblinear", penalty=penalty, C=1, random_state=42),
    )


def metrics(y, p, t=0.5):
    flag = p >= t
    tn, fp, fn, tp = confusion_matrix(y, flag, labels=[0, 1]).ravel()
    return dict(
        TN=tn,
        FP=fp,
        FN=fn,
        TP=tp,
        precision=precision_score(y, flag, zero_division=0),
        recall=recall_score(y, flag),
        F1=f1_score(y, flag),
        AUC=roc_auc_score(y, p),
    )


from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score
from xgboost import XGBClassifier


def baselines(x, y):
    models = {
        "Logistic": logistic(),
        "Forest": RandomForestClassifier(
            n_estimators=100, oob_score=True, random_state=42
        ),
        "XGB": XGBClassifier(n_estimators=100, n_jobs=2, random_state=42),
    }
    scores = {}
    for name, m in models.items():
        cv = cross_val_score(m, x, y, scoring="roc_auc", cv=CV)
        m.fit(x, y)
        train = roc_auc_score(y, m.predict_proba(x)[:, 1])
        gap = train - cv.mean()
        scores[name] = dict(
            train=train,
            cv=cv.mean(),
            sd=cv.std(),
            gap=gap,
            overfit="likely" if gap > 0.05 else "limited evidence",
        )
    return models, scores


from sklearn.model_selection import GridSearchCV, RandomizedSearchCV


def tune(x, y, models, scores):
    searches = {
        "Forest tuned": GridSearchCV(
            models["Forest"],
            dict(max_depth=[4, 8, None], min_samples_leaf=[1, 6, 18]),
            cv=CV,
            scoring="roc_auc",
        ),
        "XGB tuned": RandomizedSearchCV(
            models["XGB"],
            dict(
                max_depth=[1, 2, 3, 5],
                learning_rate=[0.03, 0.07, 0.15],
                subsample=[0.7, 0.9, 1.0],
                min_child_weight=[1, 5, 12],
            ),
            n_iter=10,
            random_state=42,
            cv=CV,
            scoring="roc_auc",
        ),
    }
    rows = []
    for name, s in searches.items():
        s.fit(x, y)
        models[name] = s.best_estimator_
        scores[name] = dict(
            cv=s.best_score_, sd=s.cv_results_["std_test_score"][s.best_index_]
        )
        rows.append(
            [name, len(s.cv_results_["params"]), str(s.best_params_), s.best_score_]
        )
    return pd.DataFrame(
        rows, columns=["model", "combinations", "best_params_", "CV AUC"]
    )


def costs(y, p):
    table = pd.DataFrame({t: metrics(y, p, t) for t in [0.2, 0.3, 0.4, 0.5]}).T.drop(
        columns="AUC"
    )
    table.index.name = "threshold"
    table["cost INR"] = 15 * table.FP + 120 * table.FN
    return table


from sklearn.inspection import permutation_importance


def explain(x, y, z, w, models):
    l1 = logistic("l1").fit(x, y)[-1].coef_[0]
    l2 = models["Logistic"][-1].coef_[0]
    forest = models["Forest"]
    imp = pd.Series(forest.feature_importances_, index=x.columns).nlargest(10)
    perm = permutation_importance(
        forest, z, w, scoring="roc_auc", n_repeats=5, random_state=42
    )
    top = pd.DataFrame(
        dict(
            impurity=imp,
            AUC_drop=pd.Series(perm.importances_mean, index=x.columns)[imp.index],
            sd=pd.Series(perm.importances_std, index=x.columns)[imp.index],
        )
    )
    weak = ", ".join(top.index[top.AUC_drop <= top.sd])
    return [
        "## Interpretation",
        f"With liblinear and C=1, L2 has {(l2 == 0).sum()} exact zeros and L1 has {(l1 == 0).sum()}. L1 drops {', '.join(x.columns[l1 == 0])}.",
        f"Untuned forest OOB accuracy is {forest.oob_score_:.6f}. Long delays break delivery promises and low ratings can signal poor service. Continuous noise variables can also rank high because trees can try more split points.",
        top,
        f"Report-only test permutations show no clear independent signal (mean AUC drop at most one repeat standard deviation) for {weak or 'none'}. Correlated features can substitute for each other.",
    ]


def fairness(z, w, p, t):
    rows = {}
    for city in ["Metro", "Tier-2"]:
        mask = z["city_tier_" + city].eq(1)
        r = metrics(w[mask], p[mask], t)
        rows[city] = dict(
            n=mask.sum(),
            positives=w[mask].sum(),
            flag_rate=(p[mask] >= t).mean(),
            recall=r["recall"],
            precision=r["precision"],
            FPR=r["FP"] / (r["FP"] + r["TN"]),
        )
    table = pd.DataFrame(rows).T
    gaps = table.iloc[:, 2:].diff().iloc[1].abs()
    return [
        "## City fairness",
        table,
        pd.DataFrame(dict(absolute_gap=gaps, acceptable=gaps <= 0.05)),
        "Use five percentage points as an exploratory tolerance for each gap. Flag share measures parity, while recall and false-positive rate assess equalized odds. Precision measures reliability among flagged orders. Small positive counts make these findings indicative only. For gaps above tolerance, collect additional Tier-2 examples and evaluate group reweighting on new validation folds.",
    ]


def evaluate(x, z, y, w, models, scores, search):
    winner = lambda names: max(names, key=lambda n: scores[n]["cv"])
    first = winner(list(models)[:3])
    best = winner(models)
    probs = {n: m.predict_proba(z)[:, 1] for n, m in models.items()}
    results = pd.DataFrame(
        {n: {**scores[n], **metrics(w, p)} for n, p in probs.items()}
    ).T.fillna("—")
    table = costs(w, probs[best])
    t = table["cost INR"].idxmin()
    print(table)
    counts = pd.DataFrame(
        [a.value_counts().to_dict() for a in [y, w]], index=["train", "test"]
    )
    counts["refund %"] = [100 * y.mean(), 100 * w.mean()]
    path = "docs/modelling_report.md"
    head = Path(path).read_text(encoding="utf8").split("## Split")[0].strip()
    cm = confusion_matrix(w, probs["Logistic"] >= 0.5)
    report(
        path,
        head,
        "## Split",
        counts,
        f"Always predicting no refund gives {1 - w.mean():.6f} accuracy. The majority class dominates accuracy. This rule misses every refund.",
        "## Logistic confusion at 0.5",
        pd.DataFrame(
            cm, index=["actual 0", "actual 1"], columns=["predict 0", "predict 1"]
        ),
        "## Model comparison at 0.5",
        "AUC ranks positives across thresholds despite imbalance. Five stratified training folds supply cv and sd. Training AUC gaps above 0.05 suggest overfitting. TN through AUC use the holdout.",
        results,
        search,
        f"Highest mean training CV AUC selects {first} for v1 and {best} for v2 before any holdout comparison.",
        "## Intervention cost",
        table,
        f"At INR 15 per false alarm and INR 120 per missed refund, {t} minimizes cost. Choosing the threshold on this test set makes its estimated savings optimistic.",
        *explain(x, y, z, w, models),
        *fairness(z, w, probs[best], t),
    )
    pd.Series(x.columns).to_json("data/processed/risk_columns.json", orient="values")
    registry = []
    for v, name in enumerate([first, best], 1):
        file = f"model_v{v}.pkl"
        joblib.dump(models[name], "models/" + file, compress=3)
        params = models[name].get_params()
        keys = [
            "logisticregression__C",
            "logisticregression__solver",
            "max_depth",
            "min_samples_leaf",
            "learning_rate",
            "n_estimators",
            "min_child_weight",
            "subsample",
            "random_state",
        ]
        registry.append(
            [
                file,
                "data/processed/orders_model.csv",
                name,
                str({k: params[k] for k in keys if k in params}),
                results.loc[name, "AUC"],
                results.loc[name, "F1"],
                date.today(),
            ]
        )
    report(
        "models/model_registry.md",
        "# Model registry",
        pd.DataFrame(
            registry,
            columns=[
                "file",
                "data",
                "type",
                "parameters",
                "test AUC",
                "test F1 at 0.5",
                "date",
            ],
        ),
    )


if __name__ == "__main__":
    x, z, y, w = split()
    models, scores = baselines(x, y)
    search = tune(x, y, models, scores)
    evaluate(x, z, y, w, models, scores, search)

