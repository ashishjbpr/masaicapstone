"""Exercise a fresh localhost server and keep the actual JSON exchanges."""

import json
from time import perf_counter

import numpy as np
import pandas as pd
import requests

from src.data import report
from src.predict import predict_batch, predict_one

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
                "How long does a card refund take for ORD000266?",
                "Where is ORD00026?",
            ]
        ],
    }
    for path, payloads in cases.items():
        for i, data in enumerate(payloads):
            start = perf_counter()
            response = requests.post(BASE + "/" + path, json=data, timeout=180)
            elapsed = (perf_counter() - start) * 1000
            invalid = i == len(payloads) - 1
            assert response.status_code == (422 if invalid else 200), response.text
            if path == "ask" and not invalid:
                reply = response.json()
                if i == 2:
                    assert reply["answer"].endswith("[P02]")
                    assert "5 to 7 business days" in reply["answer"]
                    assert reply["trace"][-1]["action"] == "search_policy"
                else:
                    assert "INR 100" in reply["answer"] and "ORD000266" in reply["answer"]
            parts += [
                f"## POST /{path} — request {i + 1}",
                block(data),
                f"HTTP {response.status_code} in {elapsed:.3f} ms",
                block(response.json()),
            ]
    return parts


def benchmark(d):
    sample = d.sample(n=100, random_state=42)
    records = sample.to_dict("records")
    predict_one(records[0])
    start = perf_counter()
    single = np.array([predict_one(r) for r in records])
    elapsed = (perf_counter() - start) * 1000
    start = perf_counter()
    batch = predict_batch(INPUT, "data/processed/risk_predictions.csv")
    total = (perf_counter() - start) * 1000
    delta = np.abs(batch[sample.index] - single).max()
    assert delta <= 1e-9
    table = pd.DataFrame(
        [
            ["single", 100, elapsed, elapsed / 100],
            ["batch", len(d), total, total / len(d)],
        ],
        columns=["mode", "orders", "total ms", "ms per order"],
    )
    return [
        "## Warm local inference",
        table,
        f"The maximum absolute difference across 100 sampled in-memory probabilities was {delta:.12g}. Batch timing includes reading and writing the CSV.",
        """Live chat uses a single order so the customer receives an immediate risk review flag.
A nightly care queue can process the complete export at once.
The batch path shares feature construction across orders and amortizes file access.
The HTTP measurements above also include request handling and initial model loading.""",
    ]


if __name__ == "__main__":
    d = pd.read_csv(INPUT).drop(columns="refund_requested")
    report("docs/api_log.md", *exchanges(d), *benchmark(d))
