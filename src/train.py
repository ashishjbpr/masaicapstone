from datetime import date
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold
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

from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)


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
