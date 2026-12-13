# Raw orders including duplicates

|                      |       min |        25% |        50% |        75% |         max |      skew |   IQR outliers |
|:---------------------|----------:|-----------:|-----------:|-----------:|------------:|----------:|---------------:|
| order_value_inr      | 95.000000 | 244.750000 | 312.000000 | 430.000000 | 8874.000000 | 12.342010 |     421.000000 |
| delivery_distance_km |  0.400000 |   2.400000 |   3.700000 |   5.400000 |   14.000000 |  1.059347 |     106.000000 |
| actual_delivery_min  | 13.000000 |  39.000000 |  49.000000 |  59.000000 |  290.000000 |  2.629385 |     108.000000 |
| restaurant_rating    |  2.500000 |   3.700000 |   4.100000 |   4.400000 |    5.000000 | -0.138545 |      13.000000 |

order_value_inr has the largest absolute skew because a few extreme purchases stretch its upper tail. Counts use both fences at 1.5 times the interquartile range.

## Pearson correlations

|                      |   refund_requested |
|:---------------------|-------------------:|
| refund_requested     |           1.000000 |
| actual_delivery_min  |           0.334324 |
| restaurant_rating    |          -0.120365 |
| order_hour           |           0.076916 |
| items_count          |           0.051157 |
| orders_last_90d      |          -0.033670 |
| avg_order_value_inr  |           0.033371 |
| delivery_distance_km |           0.019707 |
| promised_eta_min     |           0.017014 |
| customer_tenure_days |          -0.015389 |
| customer_age         |          -0.006183 |
| order_value_inr      |           0.000405 |

## Refund rates

| city_tier   |   refund % |
|:------------|-----------:|
| Metro       |  10.055521 |
| Tier-2      |  13.126492 |

| payment_mode     |   refund % |
|:-----------------|-----------:|
| Card             |  10.949868 |
| Cash on Delivery |  12.068966 |
| UPI              |  10.009058 |
| Wallet           |  11.483254 |

| weather   |   refund % |
|:----------|-----------:|
| Clear     |   9.790846 |
| Rain      |  14.468630 |
