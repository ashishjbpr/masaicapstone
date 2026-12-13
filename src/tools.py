import re
from functools import lru_cache

import pandas as pd

from src.predict import RISK_THRESHOLD, predict_one
from src.rag import retrieve


@lru_cache
def orders():
    return pd.read_csv("data/processed/orders_clean.csv").set_index(
        "order_id", drop=False
    )


def get_order_details(order_id):
    """Look up a validated synthetic order and compute signed delivery delay."""
    if not isinstance(order_id, str) or not re.fullmatch(r"ORD[0-9]{6}", order_id):
        return {"error": "Malformed order ID"}
    if order_id not in orders().index:
        return {"error": "Order not found"}
    row = orders().loc[order_id].to_dict()
    keys = "order_id city payment_mode promised_eta_min actual_delivery_min order_value_inr membership_level".split()
    return {
        **{k: row[k] for k in keys},
        "delay_min": row["actual_delivery_min"] - row["promised_eta_min"],
    }


def check_delay_compensation(order_id):
    """Apply inclusive P01 thresholds to the wallet credit in INR."""
    row = get_order_details(order_id)
    if "error" in row:
        return row
    delay = row["delay_min"]
    return dict(
        delay_min=delay,
        amount_inr=100 if delay >= 60 else 50 if delay >= 30 else 0,
        policy_id="P01",
    )


def predict_refund_risk(order_id):
    """Score a known order with the saved champion for human review."""
    row = get_order_details(order_id)
    if "error" in row:
        return row
    p = predict_one(orders().loc[order_id].drop("refund_requested").to_dict())
    return dict(probability=p, flag=p >= RISK_THRESHOLD)


def search_policy(query):
    """Return the three most similar handbook sections."""
    return {"results": retrieve(query, k=3)}
