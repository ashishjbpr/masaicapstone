"""Local, single-process demonstration API."""

from datetime import date
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from src.agent import Memory, run_agent
from src.predict import RISK_THRESHOLD, predict_one
from src.text import classify_ticket

app = FastAPI(title="Swiggy Care Copilot")
sessions = {}
lock = Lock()


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


class Order(Input):
    order_id: str = Field(pattern=r"^ORD[0-9]{6}$")
    customer_id: str = Field(pattern=r"^C[0-9]{4}$")
    order_date: date
    order_hour: int = Field(ge=0, le=23)
    city: str = Field(min_length=1)
    city_tier: Literal["Metro", "Tier-2"]
    cuisine_category: Literal[
        "North Indian", "South Indian", "Fast Food", "Biryani", "Desserts", "Chinese"
    ]
    membership_level: Literal["Basic", "Silver", "Gold"]
    payment_mode: Literal["UPI", "Card", "Wallet", "Cash on Delivery"]
    weather: Literal["Clear", "Rain"]
    items_count: int = Field(gt=0)
    order_value_inr: float = Field(gt=0)
    delivery_distance_km: float = Field(ge=0)
    promised_eta_min: int = Field(gt=0)
    actual_delivery_min: int = Field(ge=0)
    restaurant_rating: float = Field(ge=0, le=5)
    customer_age: float = Field(gt=0)
    customer_tenure_days: int = Field(ge=0)
    orders_last_90d: int = Field(ge=0)
    avg_order_value_inr: float = Field(gt=0)
    is_high_value_order: bool


class Ticket(Input):
    text: str = Field(min_length=1, max_length=3000)


class Question(Input):
    message: str = Field(min_length=1, max_length=3000)
    session_id: str = Field(min_length=1, max_length=128)


@app.get("/health")
def health():
    return {"status": "ok", "model_version": "v2"}


@app.post("/predict-risk")
def risk(order: Order):
    try:
        p = predict_one(order.model_dump(mode="json"))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return dict(probability=p, threshold=RISK_THRESHOLD, flag=p >= RISK_THRESHOLD)


@app.post("/triage")
def triage(ticket: Ticket):
    category, confidence = classify_ticket(ticket.text)
    return dict(category=category, confidence=confidence)


@app.post("/ask")
def ask(question: Question):
    with lock:
        result = run_agent(
            question.message, sessions.setdefault(question.session_id, Memory())
        )
    if not result["perception"]["valid"]:
        raise HTTPException(422, result["answer"])
    if result["trace"] and "error" in result["trace"][0]["observation"]:
        raise HTTPException(404, result["answer"])
    return {k: result[k] for k in ("answer", "trace")}
