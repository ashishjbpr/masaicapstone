import json
import re
from pathlib import Path
import pandas as pd
from src.memory import Memory
from src.data import report
from src.llm import build_prompt, mock_llm
from src.rag import MIN_SCORE
from src.text import classify_ticket
from src.tools import (
    get_order_details,
    check_delay_compensation,
    predict_refund_risk,
    search_policy,
)


def perceive(message):
    refs = re.findall(r"\bORD(?!ERS?\b)[\w-]*", message, re.I)
    category = classify_ticket(message)[0] if message.strip() else None
    return dict(
        text=message,
        order_id=refs[-1] if refs else None,
        category=category,
        valid=bool(message.strip())
        and all(re.fullmatch("ORD[0-9]{6}", r) for r in refs),
    )
