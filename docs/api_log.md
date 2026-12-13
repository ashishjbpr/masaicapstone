# Local API checks

~~~powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8000
~~~

## GET /health

~~~json
{
  "status": "ok",
  "model_version": "v2"
}
~~~

## POST /predict-risk — request 1

~~~json
{
  "order_id": "ORD001627",
  "customer_id": "C0878",
  "order_date": "2026-03-16",
  "order_hour": 22,
  "city": "Mumbai",
  "city_tier": "Metro",
  "cuisine_category": "Biryani",
  "membership_level": "Silver",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 4,
  "order_value_inr": 864,
  "delivery_distance_km": 3.0,
  "promised_eta_min": 33,
  "actual_delivery_min": 57,
  "restaurant_rating": 3.4,
  "customer_age": 29.0,
  "customer_tenure_days": 654,
  "orders_last_90d": 4,
  "avg_order_value_inr": 766,
  "is_high_value_order": true
}
~~~

HTTP 200 in 41.111 ms

~~~json
{
  "probability": 0.22572152316570282,
  "threshold": 0.2,
  "flag": true
}
~~~

## POST /predict-risk — request 2

~~~json
{
  "order_id": "ORD001259",
  "customer_id": "C0788",
  "order_date": "2026-06-17",
  "order_hour": 14,
  "city": "Jaipur",
  "city_tier": "Tier-2",
  "cuisine_category": "North Indian",
  "membership_level": "Gold",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 4,
  "order_value_inr": 276,
  "delivery_distance_km": 6.5,
  "promised_eta_min": 44,
  "actual_delivery_min": 55,
  "restaurant_rating": 4.1,
  "customer_age": 21.0,
  "customer_tenure_days": 633,
  "orders_last_90d": 21,
  "avg_order_value_inr": 337,
  "is_high_value_order": false
}
~~~

HTTP 200 in 13.034 ms

~~~json
{
  "probability": 0.04792715609073639,
  "threshold": 0.2,
  "flag": false
}
~~~

## POST /predict-risk — request 3

~~~json
{
  "order_id": "ORD001627",
  "customer_id": "C0878",
  "order_date": "2026-03-16",
  "order_hour": 22,
  "city": "Mumbai",
  "city_tier": "Metro",
  "cuisine_category": "Biryani",
  "membership_level": "Silver",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 0,
  "order_value_inr": 864,
  "delivery_distance_km": 3.0,
  "promised_eta_min": 33,
  "actual_delivery_min": 57,
  "restaurant_rating": 3.4,
  "customer_age": 29.0,
  "customer_tenure_days": 654,
  "orders_last_90d": 4,
  "avg_order_value_inr": 766,
  "is_high_value_order": true
}
~~~

HTTP 422 in 2.469 ms

~~~json
{
  "detail": [
    {
      "type": "greater_than",
      "loc": [
        "body",
        "items_count"
      ],
      "msg": "Input should be greater than 0",
      "input": 0,
      "ctx": {
        "gt": 0
      }
    }
  ]
}
~~~

## POST /triage — request 1

~~~json
{
  "text": "my order has not arrived and it is late"
}
~~~

HTTP 200 in 8066.249 ms

~~~json
{
  "category": "late_delivery",
  "confidence": 0.9999755620956421
}
~~~

## POST /triage — request 2

~~~json
{
  "text": "My card was charged but payment failed"
}
~~~

HTTP 200 in 31.575 ms

~~~json
{
  "category": "payment_failure",
  "confidence": 0.9999452829360962
}
~~~

## POST /triage — request 3

~~~json
{
  "text": "  "
}
~~~

HTTP 422 in 53.614 ms

~~~json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": [
        "body",
        "text"
      ],
      "msg": "String should have at least 1 character",
      "input": "  ",
      "ctx": {
        "min_length": 1
      }
    }
  ]
}
~~~

## POST /ask — request 1

~~~json
{
  "session_id": "example",
  "message": "My order ORD000266 was late."
}
~~~

HTTP 200 in 46.041 ms

~~~json
{
  "answer": "Order ORD000266 had a delay of 104 minutes. The wallet credit is INR 100. [P01]",
  "trace": [
    {
      "thought": "Verify the order before checking eligibility.",
      "action": "get_order_details",
      "action_input": "ORD000266",
      "observation": {
        "order_id": "ORD000266",
        "city": "Bengaluru",
        "payment_mode": "UPI",
        "promised_eta_min": 30,
        "actual_delivery_min": 134,
        "order_value_inr": 406,
        "membership_level": "Gold",
        "delay_min": 104
      }
    },
    {
      "thought": "Apply the inclusive P01 delay limits.",
      "action": "check_delay_compensation",
      "action_input": "ORD000266",
      "observation": {
        "delay_min": 104,
        "amount_inr": 100,
        "policy_id": "P01"
      }
    },
    {
      "thought": "Flag refund risk for human review.",
      "action": "predict_refund_risk",
      "action_input": "ORD000266",
      "observation": {
        "probability": 0.7570517659187317,
        "flag": true
      }
    }
  ]
}
~~~

## POST /ask — request 2

~~~json
{
  "session_id": "example",
  "message": "Will I get any compensation for it?"
}
~~~

HTTP 200 in 43.860 ms

~~~json
{
  "answer": "Order ORD000266 had a delay of 104 minutes. The wallet credit is INR 100. [P01]",
  "trace": [
    {
      "thought": "Verify the order before checking eligibility.",
      "action": "get_order_details",
      "action_input": "ORD000266",
      "observation": {
        "order_id": "ORD000266",
        "city": "Bengaluru",
        "payment_mode": "UPI",
        "promised_eta_min": 30,
        "actual_delivery_min": 134,
        "order_value_inr": 406,
        "membership_level": "Gold",
        "delay_min": 104
      }
    },
    {
      "thought": "Apply the inclusive P01 delay limits.",
      "action": "check_delay_compensation",
      "action_input": "ORD000266",
      "observation": {
        "delay_min": 104,
        "amount_inr": 100,
        "policy_id": "P01"
      }
    },
    {
      "thought": "Flag refund risk for human review.",
      "action": "predict_refund_risk",
      "action_input": "ORD000266",
      "observation": {
        "probability": 0.7570517659187317,
        "flag": true
      }
    }
  ]
}
~~~

## POST /ask — request 3

~~~json
{
  "session_id": "example",
  "message": "How long does a card refund take for ORD000266?"
}
~~~

HTTP 200 in 56.979 ms

~~~json
{
  "answer": "Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]",
  "trace": [
    {
      "thought": "Verify the order before checking eligibility.",
      "action": "get_order_details",
      "action_input": "ORD000266",
      "observation": {
        "order_id": "ORD000266",
        "city": "Bengaluru",
        "payment_mode": "UPI",
        "promised_eta_min": 30,
        "actual_delivery_min": 134,
        "order_value_inr": 406,
        "membership_level": "Gold",
        "delay_min": 104
      }
    },
    {
      "thought": "Apply the inclusive P01 delay limits.",
      "action": "check_delay_compensation",
      "action_input": "ORD000266",
      "observation": {
        "delay_min": 104,
        "amount_inr": 100,
        "policy_id": "P01"
      }
    },
    {
      "thought": "Flag refund risk for human review.",
      "action": "predict_refund_risk",
      "action_input": "ORD000266",
      "observation": {
        "probability": 0.7570517659187317,
        "flag": true
      }
    },
    {
      "thought": "Search handbook for the refund_status enquiry.",
      "action": "search_policy",
      "action_input": "How long does a card refund take for ?",
      "observation": {
        "results": [
          {
            "id": "P02",
            "text": "## P02 - Refund Timelines\nApproved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed.",
            "score": 0.7061477627198579,
            "policies": [
              "P02"
            ]
          },
          {
            "id": "P01",
            "text": "## P01 - Late Delivery Compensation\nWhen an order arrives 30 minutes or more after the promised ETA, the customer receives a 50 INR wallet credit. When it arrives 60 minutes or more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.",
            "score": 0.37645252134297336,
            "policies": [
              "P01"
            ]
          },
          {
            "id": "P05",
            "text": "## P05 - Failed Payments with Amount Deducted\nIf money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference.",
            "score": 0.35643275972774147,
            "policies": [
              "P05"
            ]
          }
        ],
        "selected_policy": "P02"
      }
    }
  ]
}
~~~

## POST /ask — request 4

~~~json
{
  "session_id": "example",
  "message": "Where is ORD00026?"
}
~~~

HTTP 422 in 42.870 ms

~~~json
{
  "detail": "Please use ORD followed by exactly six digits."
}
~~~

## Warm local inference

|    | mode   |   orders |   total ms |   ms per order |
|---:|:-------|---------:|-----------:|---------------:|
|  0 | single |      100 | 842.115700 |       8.421157 |
|  1 | batch  |     4000 |  73.661200 |       0.018415 |

The maximum absolute difference across 100 sampled in-memory probabilities was 0. Batch timing includes reading and writing the CSV.

Live chat uses a single order so the customer receives an immediate risk review flag.
A nightly care queue can process the complete export at once.
The batch path shares feature construction across orders and amortizes file access.
The HTTP measurements above also include request handling and initial model loading.
