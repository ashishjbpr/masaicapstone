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
