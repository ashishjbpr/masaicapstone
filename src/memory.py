import re

from src.rag import cosine_sim
from src.text import embed

MAX_CONTEXT_TOKENS = 150


# Accept an explicit introduction, not an arbitrary sentence containing "I am".
# An unqualified status such as "I am waiting" must not replace a known name.
WORD = r"[A-Za-z]+(?:[-'][A-Za-z]+)*"
INTRO = re.compile(
    rf"\b(?P<lead>my name is|i am)\s+(?P<name>{WORD})"
    rf"(?=\s*(?:from\b|[,.!?]|$))",
    re.IGNORECASE,
)
CITY = re.compile(rf"\bfrom\s+({WORD})(?=\s*(?:[,.!?]|$))", re.IGNORECASE)
STATUS = {
    "late",
    "angry",
    "upset",
    "unhappy",
    "sorry",
    "hungry",
    "disappointed",
    "frustrated",
    "unable",
    "still",
    "here",
    "from",
    "unwell",
    "confused",
}


def introduction(text):
    facts = {}
    match = INTRO.search(text)
    if match:
        name = match["name"].lower()
        if match["lead"].lower() == "my name is" or (
            name not in STATUS and not name.endswith("ing")
        ):
            facts["name"] = name.title()
    city = CITY.search(text)
    if city and (
        "name" in facts or re.search(r"^(?:i am |i'm )?from\b", text.strip(), re.I)
    ):
        facts["city"] = city[1].title()
    return facts


class Memory:
    def __init__(self):
        self.buffer = []
        self.facts = {}
        self.vectors = []

    def remember(self, text, answer, order_id=None):
        self.buffer.extend([dict(role="user", text=text), dict(role="AI", text=answer)])
        self.facts.update(introduction(text))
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
