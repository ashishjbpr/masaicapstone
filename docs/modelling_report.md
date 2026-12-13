# Customer segmentation

|    |        K |     inertia |   silhouette |
|---:|---------:|------------:|-------------:|
|  0 | 2.000000 | 1473.633819 |     0.533694 |
|  1 | 3.000000 |  465.906147 |     0.700049 |
|  2 | 4.000000 |  362.447989 |     0.582470 |
|  3 | 5.000000 |  305.233051 |     0.577652 |
|  4 | 6.000000 |  260.350468 |     0.491857 |

K=3 gives the strongest silhouette. Inertia drops sharply from two to three groups and subsequent splits yield smaller gains. Profiles average customers equally and refund rates weight each order equally.

| segment           |   orders_last_90d |   avg_order_value_inr |   customer_tenure_days |   customers |   refund % |
|:------------------|------------------:|----------------------:|-----------------------:|------------:|-----------:|
| Frequent regulars |         14.004854 |            278.584951 |             704.572816 |  412.000000 |   9.904031 |
| Large baskets     |          5.122222 |            740.003704 |             510.992593 |  270.000000 |  12.777778 |
| New occasional    |          2.221311 |            325.948087 |              60.986339 |  366.000000 |  11.407407 |

## Split

|       |           0 |          1 |   refund % |
|:------|------------:|-----------:|-----------:|
| train | 2858.000000 | 342.000000 |  10.687500 |
| test  |  715.000000 |  85.000000 |  10.625000 |

Always predicting no refund gives 0.893750 accuracy. The majority class dominates accuracy. This rule misses every refund.

## Logistic confusion at 0.5

|          |   predict 0 |   predict 1 |
|:---------|------------:|------------:|
| actual 0 |         713 |           2 |
| actual 1 |          67 |          18 |

## Model comparison at 0.5

AUC ranks positives across thresholds despite imbalance. Five stratified training folds supply cv and sd. Training AUC gaps above 0.05 suggest overfitting. TN through AUC use the holdout.

|              | train              |       cv |       sd | gap                 | overfit          |         TN |        FP |        FN |        TP |   precision |   recall |       F1 |      AUC |
|:-------------|:-------------------|---------:|---------:|:--------------------|:-----------------|-----------:|----------:|----------:|----------:|------------:|---------:|---------:|---------:|
| Logistic     | 0.7882603055340709 | 0.762230 | 0.025364 | 0.02602999065147904 | limited evidence | 713.000000 |  2.000000 | 67.000000 | 18.000000 |    0.900000 | 0.211765 | 0.342857 | 0.788630 |
| Forest       | 1.0                | 0.730294 | 0.015515 | 0.26970623954252404 | likely           | 713.000000 |  2.000000 | 66.000000 | 19.000000 |    0.904762 | 0.223529 | 0.358491 | 0.742460 |
| XGB          | 1.0                | 0.706093 | 0.023018 | 0.2939071446885172  | likely           | 705.000000 | 10.000000 | 67.000000 | 18.000000 |    0.642857 | 0.211765 | 0.318584 | 0.681004 |
| Forest tuned | —                  | 0.757473 | 0.023068 | —                   | —                | 714.000000 |  1.000000 | 70.000000 | 15.000000 |    0.937500 | 0.176471 | 0.297030 | 0.771699 |
| XGB tuned    | —                  | 0.775560 | 0.030202 | —                   | —                | 715.000000 |  0.000000 | 69.000000 | 16.000000 |    1.000000 | 0.188235 | 0.316832 | 0.796125 |

|    | model        |   combinations | best_params_                                                                     |   CV AUC |
|---:|:-------------|---------------:|:---------------------------------------------------------------------------------|---------:|
|  0 | Forest tuned |              9 | {'max_depth': 8, 'min_samples_leaf': 6}                                          | 0.757473 |
|  1 | XGB tuned    |             10 | {'subsample': 1.0, 'min_child_weight': 1, 'max_depth': 2, 'learning_rate': 0.03} | 0.775560 |

Highest mean training CV AUC selects Logistic for v1 and XGB tuned for v2 before any holdout comparison.

## Intervention cost

|   threshold |         TN |        FP |        FN |        TP |   precision |   recall |       F1 |    cost INR |
|------------:|-----------:|----------:|----------:|----------:|------------:|---------:|---------:|------------:|
|    0.200000 | 658.000000 | 57.000000 | 46.000000 | 39.000000 |    0.406250 | 0.458824 | 0.430939 | 6375.000000 |
|    0.300000 | 703.000000 | 12.000000 | 61.000000 | 24.000000 |    0.666667 | 0.282353 | 0.396694 | 7500.000000 |
|    0.400000 | 714.000000 |  1.000000 | 66.000000 | 19.000000 |    0.950000 | 0.223529 | 0.361905 | 7935.000000 |
|    0.500000 | 715.000000 |  0.000000 | 69.000000 | 16.000000 |    1.000000 | 0.188235 | 0.316832 | 8280.000000 |

At INR 15 per false alarm and INR 120 per missed refund, 0.2 minimizes cost. Choosing the threshold on this test set makes its estimated savings optimistic.

## Interpretation

With liblinear and C=1, L2 has 0 exact zeros and L1 has 10. L1 drops promised_eta_min, actual_delivery_min, delay_ratio, value_per_item, cuisine_category_North Indian, payment_mode_Cash on Delivery, payment_mode_Wallet, segment_Frequent regulars, segment_Large baskets, distance_band_near.

Untuned forest OOB accuracy is 0.903438. Long delays break delivery promises and low ratings can signal poor service. Continuous noise variables can also rank high because trees can try more split points.

|                      |   impurity |   AUC_drop |       sd |
|:---------------------|-----------:|-----------:|---------:|
| delay_ratio          |   0.110154 |   0.038973 | 0.014389 |
| delay_min            |   0.098784 |   0.021180 | 0.009942 |
| actual_delivery_min  |   0.085760 |   0.018396 | 0.010522 |
| value_per_item       |   0.058980 |  -0.000665 | 0.004113 |
| order_value_inr      |   0.054418 |  -0.008513 | 0.006044 |
| avg_order_value_inr  |   0.053969 |   0.001478 | 0.011002 |
| restaurant_rating    |   0.053611 |   0.027811 | 0.015466 |
| delivery_distance_km |   0.050470 |  -0.012564 | 0.005536 |
| promised_eta_min     |   0.049332 |   0.002883 | 0.006954 |
| customer_tenure_days |   0.048925 |  -0.001644 | 0.006826 |

Report-only test permutations show no clear independent signal (mean AUC drop at most one repeat standard deviation) for value_per_item, order_value_inr, avg_order_value_inr, delivery_distance_km, promised_eta_min, customer_tenure_days. Correlated features can substitute for each other.

## City fairness

|        |          n |   positives |   flag_rate |   recall |   precision |      FPR |
|:-------|-----------:|------------:|------------:|---------:|------------:|---------:|
| Metro  | 634.000000 |   67.000000 |    0.104101 | 0.447761 |    0.454545 | 0.063492 |
| Tier-2 | 166.000000 |   18.000000 |    0.180723 | 0.500000 |    0.300000 | 0.141892 |

|           |   absolute_gap | acceptable   |
|:----------|---------------:|:-------------|
| flag_rate |       0.076622 | False        |
| recall    |       0.052239 | False        |
| precision |       0.154545 | False        |
| FPR       |       0.078400 | False        |

Use five percentage points as an exploratory tolerance for each gap. Flag share measures parity, while recall and false-positive rate assess equalized odds. Precision measures reliability among flagged orders. Small positive counts make these findings indicative only. For gaps above tolerance, collect additional Tier-2 examples and evaluate group reweighting on new validation folds.
