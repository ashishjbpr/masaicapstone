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
