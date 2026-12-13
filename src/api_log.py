"""Exercise a fresh localhost server and keep the actual JSON exchanges."""

import json
from time import perf_counter
import requests
import numpy as np
import pandas as pd
from src.data import report
from src.predict import predict_one, predict_batch

BASE = "http://127.0.0.1:8000"
INPUT = "data/processed/orders_clean.csv"


def block(data):
    return "~~~json\n" + json.dumps(data, indent=2, ensure_ascii=False) + "\n~~~"


def exchanges(d):
    parts = [
        "# Local API checks",
        "~~~powershell\npython -m uvicorn app:app --host 127.0.0.1 --port 8000\n~~~",
    ]
    health = requests.get(BASE + "/health", timeout=10)
    health.raise_for_status()
    parts += ["## GET /health", block(health.json())]
    orders = d.iloc[:2].to_dict("records")
    cases = {
        "predict-risk": [*orders, dict(orders[0], items_count=0)],
        "triage": [
            dict(text=t)
            for t in [
                "my order has not arrived and it is late",
                "My card was charged but payment failed",
                "  ",
            ]
        ],
        "ask": [
            dict(session_id="example", message=t)
            for t in [
                "My order ORD000266 was late.",
                "Will I get any compensation for it?",
                "Where is ORD00026?",
            ]
        ],
    }
    for path, payloads in cases.items():
        for i, data in enumerate(payloads):
            start = perf_counter()
            response = requests.post(BASE + "/" + path, json=data, timeout=180)
            elapsed = (perf_counter() - start) * 1000
            assert response.status_code == (422 if i == 2 else 200), response.text
            parts += [
                f"## POST /{path} — request {i + 1}",
                block(data),
                f"HTTP {response.status_code} in {elapsed:.3f} ms",
                block(response.json()),
            ]
    return parts


if __name__ == "__main__":
    d = pd.read_csv(INPUT).drop(columns="refund_requested")
    report("docs/api_log.md", *exchanges(d))
