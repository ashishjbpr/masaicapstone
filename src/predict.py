from functools import lru_cache

import joblib
import pandas as pd

from src.features import build_features
from src.train import design

RISK_THRESHOLD = 0.2


@lru_cache
def load_model(version="v2"):
    if version not in ("v1", "v2"):
        raise ValueError("Unknown version")
    return joblib.load(f"models/model_{version}.pkl")


@lru_cache
def segments():
    return (
        pd.read_csv("data/processed/customer_segments.csv")
        .set_index("customer_id")
        .segment
    )


def probabilities(d):
    model = load_model()
    f = build_features(d)
    f["segment"] = f.customer_id.map(segments())
    if f.segment.isna().any():
        raise ValueError("Unknown customer_id")
    x = design(f).reindex(
        columns=pd.read_json("data/processed/risk_columns.json", typ="series").tolist(),
        fill_value=0,
    )
    return model.predict_proba(x)[:, 1].astype(float)


def predict_one(order_dict):
    return float(probabilities(pd.DataFrame([order_dict]))[0])


def predict_batch(input_csv, output_csv):
    d = pd.read_csv(input_csv)
    p = probabilities(d)
    d.assign(probability=p, flag=p >= RISK_THRESHOLD).to_csv(output_csv, index=False)
    return p
