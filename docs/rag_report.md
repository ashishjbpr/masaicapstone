# Handbook retrieval

12 whole sections and 15 fixed windows of 200 characters produce 384-dimensional embeddings. Across 180 pairs the largest absolute cosine error is 7.772e-16.

Windows 2 through 4 split sentences, separating conditions from amounts or deadlines. Overlap grants credit even when only a fragment survives.

~~~
 more after the promised ETA, the credit is 100 INR. Credits are added automatically within 24 hours and do not need a request.

## P02 - Refund Timelines
Approved refunds go back to the original paym
~~~

~~~
ent method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was pl
~~~

~~~
aced.

## P03 - Missing or Wrong Items
A missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery
~~~

## Retrieval over 12 questions

Keyword ties follow handbook order. Fixed results show every overlapping section.

|    | question                                                              | target   | section   | fixed       | keyword   | interpretation                                                                                   |
|---:|:----------------------------------------------------------------------|:---------|:----------|:------------|:----------|:-------------------------------------------------------------------------------------------------|
|  0 | My food reached after an hour, do I get anything for the wait?        | P01      | P04       | F05 P03/P04 | P04       | Food and hour point to P04's complaint window rather than ETA.                                   |
|  1 | How long until the money is back in my bank account after cancelling? | P02      | P02       | F03 P02     | P05       | Money back implies a refund, while money alone also matches reversals.                           |
|  2 | They forgot to include my raita                                       | P03      | P03       | F04 P02/P03 | P01       | Forgot raita implies a missing item without saying missing.                                      |
|  3 | The biryani was stone cold and soggy when it arrived                  | P04      | P04       | F05 P03/P04 | P04       | Cold identifies food quality.                                                                    |
|  4 | Amount debited from my UPI but the order did not go through           | P05      | P05       | F06 P04/P05 | P02       | Debited without completion means deducted without confirmation. UPI alone suggests refunds.      |
|  5 | Can I pay by cash for a 3000 rupee order?                             | P06      | P06       | F08 P06/P07 | P01       | Cash and order tie with generic order text under token overlap.                                  |
|  6 | I changed my mind right after placing the order, any charge?          | P07      | P07       | F09 P07     | P07       | Placing and charge identify cancellation.                                                        |
|  7 | Can I use two coupons together?                                       | P08      | P08       | F10 P07/P08 | P01       | Coupons means promo codes.                                                                       |
|  8 | I got a new SIM and need to update my registered number               | P09      | P09       | F11 P08/P09 | P09       | Registered number identifies the account policy.                                                 |
|  9 | The app freezes whenever I open the cart                              | P10      | P10       | F13 P10/P11 | P10       | App matches the troubleshooting heading.                                                         |
| 10 | Do Gold members pay delivery fee on small orders?                     | P11      | P11       | F08 P06/P07 | P11       | The fixed window emphasizes delivery fees and loses the membership qualification.                |
| 11 | Nobody solved my issue for three days, who do I talk to?              | P12      | P03       | F15 P12     | P02       | Unresolved escalation is implicit in nobody solved. A complaint resolution section outranks P12. |

|         |     hit@1 |     hit@3 |   hit@1 % |   hit@3 % |
|:--------|----------:|----------:|----------:|----------:|
| section | 10.000000 | 11.000000 | 83.333333 | 91.666667 |
| fixed   | 10.000000 | 11.000000 | 83.333333 | 91.666667 |
| keyword |  5.000000 |  8.000000 | 41.666667 | 66.666667 |

## Citation and refusal check

|    | question                                                              | target   |   cosine | answer                                                                                                                                                                                                                                                           | correct   |
|---:|:----------------------------------------------------------------------|:---------|---------:|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:----------|
|  0 | My food reached after an hour, do I get anything for the wait?        | P01      | 0.445999 | Complaints about cold, stale, spilled or unhygienic food must be raised within 1 hour of delivery. Verified complaints receive a refund of up to 100 percent of the affected item value and the restaurant is flagged for review. [P04]                          | False     |
|  1 | How long until the money is back in my bank account after cancelling? | P02      | 0.533959 | Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02] | True      |
|  2 | They forgot to include my raita                                       | P03      | 0.307988 | A missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers. [P03]                                                         | True      |
|  3 | The biryani was stone cold and soggy when it arrived                  | P04      | 0.276282 | Complaints about cold, stale, spilled or unhygienic food must be raised within 1 hour of delivery. Verified complaints receive a refund of up to 100 percent of the affected item value and the restaurant is flagged for review. [P04]                          | True      |
|  4 | Amount debited from my UPI but the order did not go through           | P05      | 0.519016 | If money is deducted but the order is not confirmed, the amount is reversed automatically within 48 hours. If the reversal has not appeared after 48 hours, the customer should contact care with the transaction reference. [P05]                               | True      |
|  5 | Can I pay by cash for a 3000 rupee order?                             | P06      | 0.550656 | Cash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option. [P06]                                                                              | True      |
|  6 | I changed my mind right after placing the order, any charge?          | P07      | 0.408788 | An order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled. [P07]                   | True      |
|  7 | Can I use two coupons together?                                       | P08      | 0.424650 | Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08]                                                                                 | True      |
|  8 | I got a new SIM and need to update my registered number               | P09      | 0.490538 | The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09]                    | True      |
|  9 | The app freezes whenever I open the cart                              | P10      | 0.530621 | For crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number. [P10]                                                    | True      |
| 10 | Do Gold members pay delivery fee on small orders?                     | P11      | 0.662287 | Gold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days. [P11]                                                                               | True      |
| 11 | Nobody solved my issue for three days, who do I talk to?              | P12      | 0.332236 | A missing or incorrect item must be reported within 2 hours of delivery. Care will either refund the value of the affected item or arrange a replacement delivery, whichever the customer prefers. [P03]                                                         | False     |
| 12 | What is the capital of Australia?                                     | nan      | 0.020693 | No policy found for this question.                                                                                                                                                                                                                               | True      |
| 13 | Recommend a good laptop under 60000 rupees                            | nan      | 0.138075 | No policy found for this question.                                                                                                                                                                                                                               | True      |
| 14 | How do I invest in mutual funds?                                      | nan      | 0.046191 | No policy found for this question.                                                                                                                                                                                                                               | True      |

The maximum unrelated score was 0.138075 and the minimum relevant score was 0.276282. MIN_SCORE = 0.2 falls between them. These examples calibrate the rule and cannot demonstrate generalization. Correct citations 10/12, false refusals 0/12 and correct refusals 3/3. A high score can still retrieve the wrong rule.

## Keeping policies current

A policy editor can change eligibility without collecting new labelled conversations.
Rebuilding the section index immediately exposes revised wording to retrieval.
For example, a change to the 30 or 60 minute thresholds also requires updating the P01 tool and its boundary tests.
Citations let reviewers locate the exact source of a disputed answer.
Fine-tuning alone makes outdated thresholds difficult to locate and remove.
The unrelated questions test refusal, while the missed policies show why reviewers still matter.
A trained risk model suits refund prediction because historical outcomes quantify how delay and ratings interact.
