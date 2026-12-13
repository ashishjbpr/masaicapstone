import pandas as pd


def build_features(df):
    d = df.copy()
    dates = pd.to_datetime(d.order_date)
    d["order_month"] = dates.dt.month
    d["order_dayofweek"] = dates.dt.day_of_week
    d["is_weekend"] = d.order_dayofweek >= 5
    d["delay_min"] = d.actual_delivery_min - d.promised_eta_min
    d["delay_ratio"] = d.delay_min / d.promised_eta_min
    d["value_per_item"] = d.order_value_inr / d.items_count
    d["distance_band"] = pd.cut(
        d.delivery_distance_km,
        [-float("inf"), 3, 7, float("inf")],
        labels=["near", "medium", "far"],
    )
    d["membership_level_code"] = d.membership_level.map(
        {"Basic": 0, "Silver": 1, "Gold": 2}
    )
    return pd.get_dummies(
        d,
        columns=["city_tier", "cuisine_category", "payment_mode", "weather"],
        dtype=int,
    )


if __name__ == "__main__":
    d = build_features(pd.read_csv("data/processed/orders_clean.csv"))
    assert not d.isna().any().any()
    d.to_csv("data/processed/orders_features.csv", index=False)
