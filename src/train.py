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
