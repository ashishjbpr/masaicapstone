import json
import re
from pathlib import Path

import pandas as pd

from src.data import report
from src.llm import build_prompt, mock_llm
from src.memory import Memory, introduction
from src.rag import MIN_SCORE
from src.text import classify_ticket
from src.tools import (
    check_delay_compensation,
    get_order_details,
    predict_refund_risk,
    search_policy,
)


def perceive(message):
    refs = re.findall(r"\bORD(?!ER(?:S|ED|ING)?\b)[\w-]*", message, re.I)
    category = classify_ticket(message)[0] if message.strip() else None
    return dict(
        text=message,
        order_id=refs[-1] if refs else None,
        category=category,
        valid=bool(message.strip())
        and all(re.fullmatch("ORD[0-9]{6}", r) for r in refs),
    )


# Order checks always run first. A separate policy question takes priority
# over the order's wallet credit when composing the answer.
POLICY_TOPIC = re.compile(
    r"\b(?:polic(?:y|ies)|refund\w*|reversal\w*|cancel\w*|promo\w*|coupons?|"
    r"discount\w*|cash on delivery|cod|gold|membership|missing|wrong|item\w*|"
    r"stale|cold|quality|payment\w*|debited|charged|deducted|mobile|account|"
    r"app|escalat\w*|unresolved|cashback|free delivery)\b",
    re.I,
)


def policy_query(message):
    # Keep the customer identifier out of semantic similarity calculations.
    return re.sub(r"\s+", " ", re.sub(r"\bORD[0-9]{6}\b", "", message)).strip()


QUEUE_POLICIES = {
    "late_delivery": {"P01"},
    "refund_status": {"P02"},
    "wrong_or_missing_item": {"P03"},
    "food_quality": {"P04"},
    "payment_failure": {"P05"},
    "app_or_account": {"P09", "P10"},
}
CLOSE_SCORE = 0.04


def select_policy(hits, category):
    """Break close matches using the predicted queue without relaxing the evidence floor."""
    if not hits or hits[0]["score"] < MIN_SCORE:
        return None
    preferred = QUEUE_POLICIES.get(category, set())
    floor = max(MIN_SCORE, hits[0]["score"] - CLOSE_SCORE)
    return next(
        (h for h in hits if h["score"] >= floor and h["id"] in preferred), hits[0]
    )


def run_agent(message, session):
    inp = perceive(message)
    trace = []
    history = session.history_for_prompt()
    recalled = session.recall(message)
    facts = session.facts.copy()
    context = dict(facts=facts, history=history, recalled=recalled)

    def finish(reply, order=None):
        result = dict(
            answer=reply,
            trace=trace,
            perception=inp,
            tokens=sum(len(t["text"].split()) for t in history),
            dropped=len(history) < len(session.buffer),
            recalled=recalled,
        )
        session.remember(message, reply, order)
        return result

    def call(tool, arg, rule):
        obs = tool(arg)
        trace.append(
            dict(thought=rule, action=tool.__name__, action_input=arg, observation=obs)
        )
        return obs

    if not inp["valid"]:
        return finish(
            "Please enter a message."
            if not message.strip()
            else "Please use ORD followed by exactly six digits."
        )
    lower = message.lower()
    oid = inp["order_id"]
    if not oid and re.search(r"\b(late|lateness|delay\w*|compensat\w*)\b", lower):
        oid = facts.get("order_id", None)
    chunks = []
    if oid:
        row = call(
            get_order_details, oid, "Verify the order before checking eligibility."
        )
        if "error" in row:
            return finish("Sorry, I could not find that order. Please check the ID.")
        comp = call(
            check_delay_compensation, oid, "Apply the inclusive P01 delay limits."
        )
        call(predict_refund_risk, oid, "Flag refund risk for human review.")
        chunks.append(
            dict(
                id="P01",
                text=f"Order {oid} had a delay of {comp['delay_min']} minutes. The wallet credit is INR {comp['amount_inr']}.",
            )
        )
    elif re.search(r"earlier|previously|did i ask", lower):
        if recalled:
            r = recalled[0]
            chunks.append(dict(id="MEMORY", text=f"Turn {r['turn']} — {r['text']}"))
        else:
            chunks.append(dict(id="MEMORY", text="There is no previous message."))
    elif re.search(r"remind me|what is my name|which order", lower):
        chunks.append(
            dict(
                id="MEMORY",
                text=f"Name — {facts.get('name', 'unknown')}. Last order — {facts.get('order_id', 'unknown')}.",
            )
        )
    elif introduction(message) and "?" not in message and len(message.split()) <= 8:
        chunks.append(
            dict(id="MEMORY", text="Welcome. How can I help with your order?")
        )
    if not chunks or (oid and POLICY_TOPIC.search(message)):
        hits = call(
            search_policy,
            policy_query(message),
            f"Search handbook for the {inp['category']} enquiry.",
        )["results"]
        # An unsupported policy question must never fall back to an unrelated credit.
        chosen = select_policy(hits, inp["category"])
        if chosen:
            chunks = [chosen] + [h for h in hits if h is not chosen] + chunks
        else:
            chunks = []
        trace[-1]["observation"]["selected_policy"] = chosen["id"] if chosen else None
    if chunks:
        chunks.extend(dict(id="TOOLS", text=json.dumps(t)) for t in trace)
    reply = mock_llm(build_prompt(message, chunks, context))
    return finish(reply, oid)


def actions(result):
    return [step["action"] for step in result["trace"]]


def transcript(messages):
    session = Memory()
    rows = []
    for i, message in enumerate(messages, 1):
        r = run_agent(message, session)
        recall = " / ".join(
            f"{a['turn']} ({a['score']:.6f}) {a['text']}" for a in r["recalled"]
        )
        rows.append(
            [
                i,
                message,
                r["answer"],
                ", ".join(actions(r)) or "none",
                r["tokens"],
                r["dropped"],
                recall,
            ]
        )
    return pd.DataFrame(
        rows,
        columns=[
            "turn",
            "user",
            "answer",
            "tools",
            "prompt buffer words",
            "dropped",
            "recalled",
        ],
    )


def scenarios(messages):
    rows = []
    expected = [(104, 100), (58, 50), (30, 50), (29, 0), (8, 0)]
    for i, q in enumerate(messages + ["   "]):
        r = run_agent(q, Memory())
        calls = actions(r)
        comp = next(
            (
                t["observation"]
                for t in r["trace"]
                if t["action"] == "check_delay_compensation"
            ),
            {},
        )
        if i < 5:
            ok = (comp.get("delay_min"), comp.get("amount_inr")) == expected[i] and r[
                "answer"
            ].endswith("[P01]")
        elif i == 5:
            ok = (
                calls == ["get_order_details"]
                and r["trace"][0]["observation"].get("error") == "Order not found"
            )
        elif i == 7:
            ok = calls == ["search_policy"] and r["answer"].endswith("[P02]")
        else:
            ok = not calls and "Please" in r["answer"]
        rows.append(
            [
                q.strip() or "(whitespace)",
                ", ".join(calls) or "none",
                r["answer"],
                str(comp.get("amount_inr", "—")),
                ok,
            ]
        )
    return pd.DataFrame(rows, columns=["message", "tools", "answer", "INR", "matches"])


def followup_checks():
    rows = []
    session = Memory()
    for message, expected in [
        ("Hi, I am Aarav from Pune.", "[MEMORY]"),
        ("I am waiting for my order.", "Aarav"),
        ("What is my name?", "Aarav"),
        ("How long does a card refund take for ORD000266?", "[P02]"),
        ("Can I cancel ORD000266 after the restaurant accepts?", "[P07]"),
        ("How do I report a missing item for ORD000266?", "[P03]"),
    ]:
        result = run_agent(message, session)
        assert session.facts.get("name") == "Aarav"
        if message.startswith("I am waiting"):
            rows.append(
                [message, ", ".join(actions(result)), "Saved name remains Aarav"]
            )
        else:
            assert expected in result["answer"]
            rows.append(
                [message, ", ".join(actions(result)) or "none", result["answer"]]
            )
    return pd.DataFrame(rows, columns=["message", "tools", "observed result"])


def evaluate():
    cases = json.loads(Path("src/cases.json").read_text())
    turns = transcript(cases["messages"])
    checks = scenarios(cases["scenarios"])
    report(
        "docs/agent_report.md",
        "# Care workflow",
        """| Condition in priority order | Action |
|---|---|
| Empty or malformed | Refuse without tools |
| Explicit ID or remembered ID for delay or compensation | Look up once and stop on error. Otherwise compute credit and risk regardless of category |
| Earlier question | Quote the closest prior user turn |
| Name or order reminder | Read key facts |
| Short introduction without a question | Acknowledge the greeting |
| Other enquiries in any ticket category | Search the handbook and require the score threshold |
| Policy topic alongside an ID, including refunds, cancellations and missing items | Run all order checks first, then search without the ID. Answer the policy question first or refuse if evidence is insufficient |

The agent searches the full handbook. When scores are within 0.04 of the leader and meet MIN_SCORE, the predicted queue breaks the tie. Late delivery favors P01, refund status P02, missing items P03, food quality P04, payment failure P05 and app or account issues P09 or P10. Otherwise the highest cosine wins. This heuristic leaves the Part D retrieval rankings unchanged. The trace records the rule, tool, argument, original ranking and selected policy.

An introduction can set or correct the customer name. Ordinary updates such as "I am waiting for my order" leave the existing name intact.""",
        "## Session",
        "Counts refer to whitespace words in the prior buffer sent with each prompt. Recall is ranked before inserting the current question.",
        turns,
        "Turn 3 reuses the order ID in key facts. Turn 11 reads the same dictionary after the introduction has left the buffer view. Turn 12 uses vector recall of turn 6, with cosine shown in the recalled column.",
        "## Fresh sessions and extra blank check",
        checks,
        "## Additional identity and mixed policy checks",
        followup_checks(),
        """## Why one agent

One controller can enforce the same order validation for every ticket class.
A single session owns the facts and history, avoiding conflicting copies.
The four local tools have short calls and deterministic responsibilities.
Each tool result remains visible in one trace for review.
Separate agents would help if payments required privileged access or asynchronous review.
A triage agent would hand a redacted issue and verified order ID to a payments specialist.
That specialist would return an outcome and policy ID to a response agent, keeping payment details private.""",
    )
    assert checks.matches.all() and turns["prompt buffer words"].max() <= 150
    assert "104 minutes" in turns.answer.iloc[2] and "INR 100" in turns.answer.iloc[2]
    assert turns.dropped.iloc[10] and all(
        s in turns.answer.iloc[10] for s in ["Aarav", "ORD000266"]
    )
    assert "Turn 6" in turns.answer.iloc[11]


if __name__ == "__main__":
    evaluate()
