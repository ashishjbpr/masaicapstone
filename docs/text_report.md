# Ticket routing

|    | original                                                                              | cleaned                                                                           | stemmed                                            |
|---:|:--------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------|
|  0 | I was promised a refund but nothing has come back to my account, very disappointed!!! | i was promised a refund but nothing has come back to my account very disappointed | promis refund come account disappoint              |
|  1 | GOT PANEER INSTEAD OF CHICKEN, WRONG ITEM DELIVERED, THIS IS URGENT                   | got paneer instead of chicken wrong item delivered this is urgent                 | got paneer instead chicken wrong item deliv urgent |
|  2 | CARD WAS CHARGED AND THE APP SAYS PAYMENT PENDING, THIS IS URGENT                     | card was charged and the app says payment pending this is urgent                  | card charg app say payment pend urgent             |
|  3 | incomplete order delivered, the raita is absent https://help.example.com/t/6474       | incomplete order delivered the raita is absent                                    | incomplet order deliv raita absent                 |
|  4 | order delayed by almost an hour, nobody is updating me, thanks                        | order delayed by almost an hour nobody is updating me thanks                      | order delay hour updat thank                       |

Porter stemming groups surface forms cheaply for routing. A dictionary lemmatizer keeps the nouns delivery, quality and application intact. Porter produces deliveri, qualiti, applic.

|    | method          |   vocabulary | shape      |    zero % |
|---:|:----------------|-------------:|:-----------|----------:|
|  0 | CountVectorizer |          170 | (900, 170) | 96.125490 |
|  1 | TfidfVectorizer |          170 | (900, 170) | 96.125490 |

Ticket index 0 after preprocessing — promis refund come account disappoint. For refund, TF = 1/5, IDF = ln(900/129) = 1.94258236. Product = 0.38851647.

|            |   manual weight |
|:-----------|----------------:|
| come       |        0.716704 |
| promis     |        0.562682 |
| account    |        0.522548 |
| disappoint |        0.507943 |
| refund     |        0.388516 |

| category              |   count |
|:----------------------|--------:|
| refund_status         |     150 |
| wrong_or_missing_item |     150 |
| payment_failure       |     150 |
| late_delivery         |     150 |
| app_or_account        |     150 |
| food_quality          |     150 |

## Shared holdout

The stratified split uses seed 42. Rows are true categories and columns are predicted categories. Both classifiers use only training labels.

## Network

Adam uses learning rate 0.01. Dropout of 0.25 discourages reliance on individual hidden units. Cross-entropy consumes raw logits and integer labels.

|    |      epoch |     loss |
|---:|-----------:|---------:|
|  0 |  10.000000 | 0.587854 |
|  1 |  20.000000 | 0.132542 |
|  2 |  30.000000 | 0.057750 |
|  3 |  40.000000 | 0.027564 |
|  4 |  50.000000 | 0.020904 |
|  5 |  60.000000 | 0.011395 |
|  6 |  70.000000 | 0.010055 |
|  7 |  80.000000 | 0.007971 |
|  8 |  90.000000 | 0.007195 |
|  9 | 100.000000 | 0.007297 |

## TF-IDF

|                       |   precision |   recall |   f1-score |    support |
|:----------------------|------------:|---------:|-----------:|-----------:|
| app_or_account        |    0.933333 | 0.933333 |   0.933333 |  30.000000 |
| food_quality          |    1.000000 | 0.966667 |   0.983051 |  30.000000 |
| late_delivery         |    0.935484 | 0.966667 |   0.950820 |  30.000000 |
| payment_failure       |    0.937500 | 1.000000 |   0.967742 |  30.000000 |
| refund_status         |    0.964286 | 0.900000 |   0.931034 |  30.000000 |
| wrong_or_missing_item |    0.966667 | 0.966667 |   0.966667 |  30.000000 |
| macro avg             |    0.956212 | 0.955556 |   0.955441 | 180.000000 |

|                       |   app_or_account |   food_quality |   late_delivery |   payment_failure |   refund_status |   wrong_or_missing_item |
|:----------------------|-----------------:|---------------:|----------------:|------------------:|----------------:|------------------------:|
| app_or_account        |               28 |              0 |               1 |                 1 |               0 |                       0 |
| food_quality          |                0 |             29 |               0 |                 0 |               1 |                       0 |
| late_delivery         |                1 |              0 |              29 |                 0 |               0 |                       0 |
| payment_failure       |                0 |              0 |               0 |                30 |               0 |                       0 |
| refund_status         |                1 |              0 |               0 |                 1 |              27 |                       1 |
| wrong_or_missing_item |                0 |              0 |               1 |                 0 |               0 |                      29 |

## MLP

|                       |   precision |   recall |   f1-score |    support |
|:----------------------|------------:|---------:|-----------:|-----------:|
| app_or_account        |    0.935484 | 0.966667 |   0.950820 |  30.000000 |
| food_quality          |    1.000000 | 0.966667 |   0.983051 |  30.000000 |
| late_delivery         |    1.000000 | 0.966667 |   0.983051 |  30.000000 |
| payment_failure       |    0.967742 | 1.000000 |   0.983607 |  30.000000 |
| refund_status         |    0.966667 | 0.966667 |   0.966667 |  30.000000 |
| wrong_or_missing_item |    1.000000 | 1.000000 |   1.000000 |  30.000000 |
| macro avg             |    0.978315 | 0.977778 |   0.977866 | 180.000000 |

|                       |   app_or_account |   food_quality |   late_delivery |   payment_failure |   refund_status |   wrong_or_missing_item |
|:----------------------|-----------------:|---------------:|----------------:|------------------:|----------------:|------------------------:|
| app_or_account        |               29 |              0 |               0 |                 1 |               0 |                       0 |
| food_quality          |                0 |             29 |               0 |                 0 |               1 |                       0 |
| late_delivery         |                1 |              0 |              29 |                 0 |               0 |                       0 |
| payment_failure       |                0 |              0 |               0 |                30 |               0 |                       0 |
| refund_status         |                1 |              0 |               0 |                 0 |              29 |                       0 |
| wrong_or_missing_item |                0 |              0 |               0 |                 0 |               0 |                      30 |

## F1 comparison

|                       |   TF-IDF |      MLP |
|:----------------------|---------:|---------:|
| app_or_account        | 0.933333 | 0.950820 |
| food_quality          | 0.983051 | 0.983051 |
| late_delivery         | 0.950820 | 0.983051 |
| payment_failure       | 0.967742 | 0.983607 |
| refund_status         | 0.931034 | 0.966667 |
| wrong_or_missing_item | 0.966667 | 1.000000 |
| macro avg             | 0.955441 | 0.977866 |

Loss falls from 0.587854 at epoch 10 to 0.007297 at epoch 100, showing fit to the training examples. Training macro-F1 1.000000 versus test 0.977866 suggests some overfitting to template wording.

|    | model   | ticket                                                                                                                                                       | true           | predicted             | likely cause                                         |
|---:|:--------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------|:---------------|:----------------------|:-----------------------------------------------------|
|  0 | MLP     | cancelled my order last week and the money has not returned, also the app crashes every time I open the cart, thanks order #ORD000755 @support #worstservice | refund_status  | app_or_account        | Second complaint points toward app_or_account        |
|  1 | MLP     | The food was cold and tasted stale when it arrived, also i was promised a refund but nothing has come back to my account, this is urgent!!!                  | food_quality   | refund_status         | Second complaint points toward refund_status         |
|  2 | MLP     | the delivery partner is taking forever and the tracker is stuck, also the promo code field does not load and the screen goes blank                           | late_delivery  | app_or_account        | Second complaint points toward app_or_account        |
|  3 | MLP     | unable to update my delivery address in the application, also the wallet payment did not go through yet money is gone order #ORD001761                       | app_or_account | payment_failure       | Second complaint points toward payment_failure       |
|  4 | TF-IDF  | Cancelled my order last week and the money has not returned, also they packed the wrong item and forgot the extra side, this is urgent!!!                    | refund_status  | wrong_or_missing_item | Second complaint points toward wrong_or_missing_item |

Route with MLP because it leads on macro-F1, which weights all six queues equally. This mandated test-set decision biases the reported routing estimate upward.
