"""Offline regression checks against the checked-in artifacts."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd

from src.agent import Memory, actions, perceive, run_agent, select_policy
from src.data import clean_orders, read_orders
from src.features import build_features
from src.llm import REFUSAL, TEMPLATE, build_prompt, mock_llm
from src.predict import RISK_THRESHOLD, load_model, predict_batch, predict_one
from src.rag import OUT, answer, retrieve, section_chunks
from src.text import classify_ticket, clean_text, tfidf_manual
from src.tools import check_delay_compensation
from src.train import costs, split


class Acceptance(unittest.TestCase):
    def test_inputs(self):
        d = read_orders("data/raw/orders.csv")
        self.assertEqual(d.shape, (4080, 21))
        self.assertEqual(d.duplicated().sum(), 80)
        f = build_features(clean_orders(d))
        self.assertEqual(
            (
                len(f),
                f.order_id.nunique(),
                f.refund_requested.sum(),
                f.is_high_value_order.sum(),
            ),
            (4000, 4000, 427, 410),
        )
        self.assertFalse(f.isna().any().any())

    def test_versions_and_predictions(self):
        _, z, _, w = split()
        for version in ("v1", "v2"):
            p = load_model(version).predict_proba(z)[:, 1]
            self.assertEqual(len(p), 800)
        self.assertEqual(costs(w, p)["cost INR"].idxmin(), RISK_THRESHOLD)
        path = "data/processed/orders_clean.csv"
        d = pd.read_csv(path).drop(columns="refund_requested")
        with TemporaryDirectory() as tmp:
            values = predict_batch(path, Path(tmp) / "risk.csv")
        np.testing.assert_allclose(values[z.index], p, atol=1e-9, rtol=0)
        sample = d.sample(20, random_state=42)
        singles = [predict_one(r) for r in sample.to_dict("records")]
        np.testing.assert_allclose(values[sample.index], singles, atol=1e-9, rtol=0)

    def test_text(self):
        self.assertEqual(
            clean_text("Hi! order #ORD000123 @care #late https://example.org 12"), "hi"
        )
        self.assertAlmostEqual(tfidf_manual(["a a b", "b"], 0, "a"), 2 * np.log(2) / 3)
        pipe = joblib.load("models/ticket_tfidf_v1.pkl")
        self.assertEqual(len(pipe.classes_), 6)
        self.assertEqual(
            classify_ticket("my order has not arrived and it is late")[0],
            "late_delivery",
        )

    def test_committed_prompt(self):
        self.assertEqual(
            Path("prompts/system_prompt.md").read_text(encoding="utf8"), TEMPLATE
        )
        for label in ("Goal", "Context", "Constraint", "Format", "Example"):
            self.assertIn(label, TEMPLATE.splitlines())

    def test_policy(self):
        self.assertEqual(
            len(
                section_chunks(Path("data/raw/policies.md").read_text(encoding="utf8"))
            ),
            12,
        )
        for q in OUT:
            self.assertEqual(answer(q), REFUSAL)
        hits = retrieve("card refund timeline")
        self.assertEqual(hits[0]["id"], "P02")
        self.assertTrue(hits[0]["score"] >= hits[1]["score"] >= hits[2]["score"])
        prompt = build_prompt("refund", hits, [])
        self.assertEqual(mock_llm(prompt), mock_llm(prompt))
        self.assertTrue(mock_llm(prompt).endswith("[P02]"))

    def test_identity(self):
        session = Memory()
        run_agent("Hi, I am Aarav from Pune.", session)
        for message in [
            "I am waiting for my order.",
            "I am upset.",
            "I am calling from work.",
        ]:
            run_agent(message, session)
        self.assertEqual(session.facts, {"name": "Aarav", "city": "Pune"})
        self.assertIn("Aarav", run_agent("What is my name?", session)["answer"])
        run_agent("My name is Neha.", session)
        self.assertEqual(session.facts.get("name"), "Neha")

    def test_order_with_policy(self):
        for question, policy in [
            ("How long does a card refund take for ORD000266?", "[P02]"),
            ("Can I cancel ORD000266 after the restaurant accepts?", "[P07]"),
            ("How do I report a missing item for ORD000266?", "[P03]"),
        ]:
            with self.subTest(question=question):
                r = run_agent(question, Memory())
                self.assertEqual(
                    actions(r),
                    [
                        "get_order_details",
                        "check_delay_compensation",
                        "predict_refund_risk",
                        "search_policy",
                    ],
                )
                self.assertTrue(r["answer"].endswith(policy), r["answer"])
                self.assertNotIn("ORD000266", r["trace"][-1]["action_input"])
                if policy == "[P02]":
                    self.assertIn("5 to 7 business days", r["answer"])
        for oid, expected in [("ORD00026", []), ("ORD999999", ["get_order_details"])]:
            self.assertEqual(
                actions(run_agent(f"Card refund for {oid}?", Memory())), expected
            )

    def test_category_tie_break(self):
        hits = [{"id": "P05", "score": 0.52}, {"id": "P02", "score": 0.50}]
        self.assertEqual(select_policy(hits, "refund_status")["id"], "P02")
        self.assertEqual(select_policy(hits, "payment_failure")["id"], "P05")
        hits[1]["score"] = 0.3
        self.assertEqual(select_policy(hits, "refund_status")["id"], "P05")
        self.assertIsNone(select_policy([{"id": "P02", "score": 0.1}], "refund_status"))

    def test_agent(self):
        self.assertTrue(perceive("I ordered lunch")["valid"])
        for q, n in [("", 0), ("ORD00026", 0), ("ORD999999", 1)]:
            self.assertEqual(len(actions(run_agent(q, Memory()))), n)
        self.assertEqual(check_delay_compensation("ORD000009")["amount_inr"], 50)
        self.assertEqual(check_delay_compensation("ORD000001")["amount_inr"], 0)
        session = Memory()
        run_agent("ORD000266 was late", session)
        result = run_agent("Any compensation?", session)
        self.assertIn("INR 100", result["answer"])
        for step in result["trace"]:
            self.assertEqual(
                set(step), {"thought", "action", "action_input", "observation"}
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
