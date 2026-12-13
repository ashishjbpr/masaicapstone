# Model registry

|    | file         | data                            | type      | parameters                                                                                                                |   test AUC |   test F1 at 0.5 | date       |
|---:|:-------------|:--------------------------------|:----------|:--------------------------------------------------------------------------------------------------------------------------|-----------:|-----------------:|:-----------|
|  0 | model_v1.pkl | data/processed/orders_model.csv | Logistic  | {'logisticregression__C': 1, 'logisticregression__solver': 'liblinear'}                                                   |   0.788630 |         0.342857 | 2026-12-13 |
|  1 | model_v2.pkl | data/processed/orders_model.csv | XGB tuned | {'max_depth': 2, 'learning_rate': 0.03, 'n_estimators': 100, 'min_child_weight': 1, 'subsample': 1.0, 'random_state': 42} |   0.796125 |         0.316832 | 2026-12-13 |
