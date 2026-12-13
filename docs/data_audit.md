# Raw orders

|    |   rows |   columns |   duplicates |
|---:|-------:|----------:|-------------:|
|  0 |   4080 |        21 |           80 |

|                      | dtypes   |   missing |
|:---------------------|:---------|----------:|
| order_id             | str      |         0 |
| customer_id          | str      |         0 |
| order_date           | str      |         0 |
| order_hour           | int64    |         0 |
| city                 | str      |         0 |
| city_tier            | str      |         0 |
| cuisine_category     | str      |         0 |
| membership_level     | str      |         0 |
| payment_mode         | str      |         0 |
| weather              | str      |         0 |
| items_count          | int64    |         0 |
| order_value_inr      | int64    |         0 |
| delivery_distance_km | float64  |         0 |
| promised_eta_min     | int64    |         0 |
| actual_delivery_min  | int64    |         0 |
| restaurant_rating    | float64  |       169 |
| customer_age         | float64  |       195 |
| customer_tenure_days | int64    |         0 |
| orders_last_90d      | int64    |         0 |
| avg_order_value_inr  | int64    |         0 |
| refund_requested     | int64    |         0 |

|                      |       count |       mean |        std |        min |        25% |        50% |        75% |         max |
|:---------------------|------------:|-----------:|-----------:|-----------:|-----------:|-----------:|-----------:|------------:|
| order_hour           | 4080.000000 |  17.283333 |   3.780392 |  10.000000 |  14.000000 |  18.000000 |  20.000000 |   23.000000 |
| items_count          | 4080.000000 |   3.589216 |   1.583620 |   1.000000 |   2.000000 |   3.000000 |   5.000000 |    9.000000 |
| order_value_inr      | 4080.000000 | 397.343873 | 370.399715 |  95.000000 | 244.750000 | 312.000000 | 430.000000 | 8874.000000 |
| delivery_distance_km | 4080.000000 |   4.132034 |   2.368741 |   0.400000 |   2.400000 |   3.700000 |   5.400000 |   14.000000 |
| promised_eta_min     | 4080.000000 |  36.512255 |   9.917178 |  15.000000 |  29.000000 |  35.000000 |  42.000000 |   80.000000 |
| actual_delivery_min  | 4080.000000 |  50.958333 |  18.839660 |  13.000000 |  39.000000 |  49.000000 |  59.000000 |  290.000000 |
| restaurant_rating    | 3911.000000 |   4.084045 |   0.491884 |   2.500000 |   3.700000 |   4.100000 |   4.400000 |    5.000000 |
| customer_age         | 3885.000000 |  40.797683 |  13.888690 |  18.000000 |  28.000000 |  41.000000 |  53.000000 |   65.000000 |
| customer_tenure_days | 4080.000000 | 557.573529 | 293.421539 |   3.000000 | 417.750000 | 588.000000 | 755.000000 | 1309.000000 |
| orders_last_90d      | 4080.000000 |  10.912990 |   5.775062 |   1.000000 |   5.000000 |  13.000000 |  15.000000 |   22.000000 |
| avg_order_value_inr  | 4080.000000 | 370.720343 | 184.174252 | 156.000000 | 262.000000 | 298.500000 | 355.000000 |  963.000000 |
| refund_requested     | 4080.000000 |   0.106863 |   0.308977 |   0.000000 |   0.000000 |   0.000000 |   0.000000 |    1.000000 |

## Cleaning

Keeping the first exact copy leaves 4000 unique IDs and 0 missing cells. Dates use day-month-year.
The median rating (4.1) retains a typical point on the bounded rating scale. Median age (41.0) limits sensitivity to unusually old or young customers.
The IQR fences flag 410 purchases. Deleting them would remove many plausible large baskets along with the eight injected extremes.

## Features

Distance bands are near up to 3 km, medium above 3 through 7 km and far above 7 km.
Basic, Silver and Gold map to 0, 1 and 2. Alphabetical coding would place Gold below Silver and reverse their relative benefits.
Scaling within each training fold keeps validation and test distributions out of the fitted scaler. Full-table imputation, outlier fences and customer segmentation remain a known simplification that exposes some distribution information.

