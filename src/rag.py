import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity

from src.data import report
from src.text import embed

STORE = Path("data/processed/policies.json")
QUESTIONS = json.loads(Path("src/questions.json").read_text())
OUT = [
    "What is the capital of Australia?",
    "Recommend a good laptop under 60000 rupees",
    "How do I invest in mutual funds?",
]


def section_chunks(text):
    matches = list(re.finditer(r"^## (P\d{2})", text, re.M))
    return [
        dict(
            id=m[1],
            text=text[m.start() : end].strip(),
            start=m.start(),
            end=end,
            policies=[m[1]],
        )
        for m, end in zip(matches, [m.start() for m in matches[1:]] + [len(text)])
    ]


def fixed_chunks(text):
    sections = section_chunks(text)
    return [
        dict(
            id=f"F{i // 200 + 1:02}",
            text=text[i : i + 200],
            policies=[
                s["id"] for s in sections if s["start"] < i + 200 and s["end"] > i
            ],
        )
        for i in range(0, len(text), 200)
    ]


def cosine_sim(a, b):
    den = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / den) if den else 0.0


def index():
    text = Path("data/raw/policies.md").read_text(encoding="utf8")
    sections, fixed = section_chunks(text), fixed_chunks(text)
    assert len(sections) == 12
    for chunks in (sections, fixed):
        matrix = embed([c["text"] for c in chunks])
        assert matrix.shape == (len(chunks), 384)
        for c, v in zip(chunks, matrix):
            c["vector"] = v.tolist()
    a, b = ([c["vector"] for c in group] for group in [sections, fixed])
    diff = np.abs(
        cosine_similarity(a, b) - np.array([[cosine_sim(i, j) for j in b] for i in a])
    ).max()
    assert diff < 1e-6
    STORE.write_text(json.dumps(sections), encoding="utf8")
    return sections, fixed, diff


def retrieve(query, k=3, store=STORE):
    if isinstance(store, (str, Path)):
        store = json.loads(Path(store).read_text(encoding="utf8"))
    q = embed([query])[0].astype(float)
    return sorted(
        [
            dict(
                id=c["id"],
                text=c["text"],
                score=cosine_sim(q, c["vector"]),
                policies=c["policies"],
            )
            for c in store
        ],
        key=lambda r: -r["score"],
    )[:k]


def keywords(query, store):
    def words(s):
        return set(re.findall("[a-z0-9]+", s.lower())) - ENGLISH_STOP_WORDS

    q = words(query)
    return sorted(store, key=lambda c: -len(q & words(c["text"])))[:3]


def compare(sections, fixed):
    notes = [
        "Food and hour point to P04's complaint window rather than ETA.",
        "Money back implies a refund, while money alone also matches reversals.",
        "Forgot raita implies a missing item without saying missing.",
        "Cold identifies food quality.",
        "Debited without completion means deducted without confirmation. UPI alone suggests refunds.",
        "Cash and order tie with generic order text under token overlap.",
        "Placing and charge identify cancellation.",
        "Coupons means promo codes.",
        "Registered number identifies the account policy.",
        "App matches the troubleshooting heading.",
        "The fixed window emphasizes delivery fees and loses the membership qualification.",
        "Unresolved escalation is implicit in nobody solved. A complaint resolution section outranks P12.",
    ]
    methods = ["section", "fixed", "keyword"]
    counts = {name: [0, 0] for name in methods}
    rows = []
    for (q, target), note in zip(QUESTIONS, notes):
        row = [q, target]
        for name, hits in zip(
            methods,
            [
                retrieve(q, store=sections),
                retrieve(q, store=fixed),
                keywords(q, sections),
            ],
        ):
            row.append(
                hits[0]["id"] + " " + "/".join(hits[0]["policies"])
                if name == "fixed"
                else hits[0]["id"]
            )
            for i, k in enumerate([1, 3]):
                counts[name][i] += int(any(target in c["policies"] for c in hits[:k]))
        rows.append(row + [note])
    scores = pd.DataFrame(counts, index=["hit@1", "hit@3"]).T
    for k in ("hit@1", "hit@3"):
        scores[k + " %"] = scores[k] * 100 / len(QUESTIONS)
    return [
        pd.DataFrame(rows, columns=["question", "target", *methods, "interpretation"]),
        scores,
    ]


from src.llm import REFUSAL, build_prompt, mock_llm

MIN_SCORE = 0.20


def answer(query):
    hits = retrieve(query)
    return mock_llm(
        build_prompt(query, hits if hits[0]["score"] >= MIN_SCORE else [], [])
    )


def check():
    rows = []
    for q, target in QUESTIONS + [(q, None) for q in OUT]:
        reply = answer(q)
        rows.append(
            [
                q,
                target,
                retrieve(q)[0]["score"],
                reply,
                reply.endswith(f"[{target}]") if target else reply == REFUSAL,
            ]
        )
    table = pd.DataFrame(
        rows, columns=["question", "target", "cosine", "answer", "correct"]
    )
    inside, outside = table.iloc[:12], table.iloc[12:]
    return [
        "## Citation and refusal check",
        table,
        f"The maximum unrelated score was {outside.cosine.max():.6f} and the minimum relevant score was {inside.cosine.min():.6f}. MIN_SCORE = {MIN_SCORE} falls between them. These examples calibrate the rule and cannot demonstrate generalization. Correct citations {inside.correct.sum()}/12, false refusals {(inside.answer == REFUSAL).sum()}/12 and correct refusals {outside.correct.sum()}/3. A high score can still retrieve the wrong rule.",
    ]


def evaluate():
    sections, fixed, diff = index()
    examples = ["~~~\n" + c["text"] + "\n~~~" for c in fixed[1:4]]
    report(
        "docs/rag_report.md",
        "# Handbook retrieval",
        f"{len(sections)} whole sections and {len(fixed)} fixed windows of 200 characters produce 384-dimensional embeddings. Across {len(sections) * len(fixed)} pairs the largest absolute cosine error is {diff:.3e}.",
        "Windows 2 through 4 split sentences, separating conditions from amounts or deadlines. Overlap grants credit even when only a fragment survives.",
        *examples,
        "## Retrieval over 12 questions",
        "Keyword ties follow handbook order. Fixed results show every overlapping section.",
        *compare(sections, fixed),
        *check(),
        """## Keeping policies current

A policy editor can change eligibility without collecting new labelled conversations.
Rebuilding the section index immediately exposes revised wording to retrieval.
For example, a change to the 30 or 60 minute thresholds also requires updating the P01 tool and its boundary tests.
Citations let reviewers locate the exact source of a disputed answer.
Fine-tuning alone makes outdated thresholds difficult to locate and remove.
The unrelated questions test refusal, while the missed policies show why reviewers still matter.
A trained risk model suits refund prediction because historical outcomes quantify how delay and ratings interact.""",
    )


if __name__ == "__main__":
    evaluate()

