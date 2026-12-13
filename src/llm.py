"""Render and parse a deterministic, source-constrained care prompt."""

import json
import re
from pathlib import Path

TEMPLATE = """Goal
Answer the customer's care question using the supplied evidence.
Question {query}
History {history}

Context
{context}

Constraint
Use only the first supported context chunk. Cite its policy ID or MEMORY. Keep the reply under 80 words. If evidence is insufficient, say exactly No policy found for this question.

Format
One plain paragraph followed by a space and the source tag in square brackets, or the exact refusal without a tag.

Example
Question When will my approved wallet refund arrive?
Context [P02] Wallet refunds are instant.
Answer Wallet refunds are instant. [P02]

Question Where is Canberra?
Context INSUFFICIENT
Answer No policy found for this question.
"""

REFUSAL = "No policy found for this question."


def build_prompt(query, chunks, history):
    lines = []
    for c in chunks:
        tag = c["id"]
        text = re.sub(r"^## P\d+ - [^\n]+\n", "", c["text"])
        lines.append(f"[{tag}] " + " ".join(text.split()))
    return TEMPLATE.format(
        query=json.dumps(query),
        history=json.dumps(history, default=str),
        context="\n".join(lines) or "INSUFFICIENT",
    )


def mock_llm(prompt):
    line = prompt.split("\nContext\n", 1)[1].splitlines()[0]
    match = re.fullmatch(r"\[(P\d{2}|MEMORY)\] (.+)", line)
    if not match:
        return REFUSAL
    return " ".join(match[2].split()[:78]) + f" [{match[1]}]"


if __name__ == "__main__":
    Path("prompts").mkdir(exist_ok=True)
    Path("prompts/system_prompt.md").write_text(TEMPLATE, encoding="utf8")
