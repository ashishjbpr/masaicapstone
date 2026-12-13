import re

from src.rag import cosine_sim
from src.text import embed

MAX_CONTEXT_TOKENS = 150


class Memory:
    def __init__(self):
        self.buffer = []
        self.facts = {}
        self.vectors = []

    def remember(self, text, answer, order_id=None):
        self.buffer.extend([dict(role="user", text=text), dict(role="AI", text=answer)])
        for field, pattern in [
            ("name", r"\b(?:i am|my name is)\s+([a-z]+)"),
            ("city", r"\bfrom\s+([a-z]+)"),
        ]:
            match = re.search(pattern, text, re.I)
            if match:
                self.facts[field] = match[1].title()
        if order_id:
            self.facts["order_id"] = order_id
        self.vectors.append((len(self.vectors) + 1, text, embed([text])[0]))

    def recall(self, query, k=2):
        if not self.vectors:
            return []
        q = embed([query])[0]
        ranked = [
            dict(turn=i, text=s, score=cosine_sim(q, v)) for i, s, v in self.vectors
        ]
        return sorted(ranked, key=lambda r: -r["score"])[:k]

    def history_for_prompt(self):
        remaining = MAX_CONTEXT_TOKENS
        view = []
        for item in reversed(self.buffer):
            remaining -= len(item["text"].split())
            if remaining < 0:
                break
            view.append(item)
        return view[::-1]
