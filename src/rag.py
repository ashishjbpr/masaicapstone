import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity
from src.text import embed
from src.data import report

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
