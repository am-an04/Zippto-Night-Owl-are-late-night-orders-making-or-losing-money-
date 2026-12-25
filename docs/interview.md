# Night Owl | 20-minute walkthrough

Start with the decision. Walk a single sale from the CSV through IST conversion, its refund, rider rate, fee and store allocation. Compare one treatment assignee with no orders with one who ordered twice. End with what the experiment cannot tell us. Reproduce the following answers from the named files before using them.

## Brief and architecture

1. **What problem did you solve?** Whether opening night stores pays for itself and whether the fee waiver generates enough extra contribution.
2. **How would you summarize it in one sentence?** Keep a smaller paid pilot because nights lose INR 21.52 per order and the fee waiver lowers contribution despite higher frequency.
3. **Why separate these two decisions?** The randomized assignment changes fees. Store opening was common to all eligible customers.
4. **What is the data window?** Sixteen weeks of sales from 3 August through 22 November 2026, with launch on 28 September.
5. **Where does execution start?** run_pipeline.py calls build, economics, experiment, forecast, an independent check and PDF generation.
6. **Why a local database?** DuckDB runs joins, groupings and repeatable SQL on a single file without a server.
7. **What does pandas do?** It profiles and normalizes source rows, constructs user outcomes and independently recomputes answers.
8. **Why check the archive digest?** It prevents a different extract from silently changing the population underlying the report.
9. **What is the fact grain?** One legitimate delivered order, enriched with customer assignment, refund total and costs.
10. **Why a separate ledger?** It can carry idle costs without inventing an order or buyer.

## Cleaning and validation

11. **What initial assumption failed?** Alias mapping after lowercasing left trailing whitespace. Store mismatches exposed 20,665 affected rows.
12. **How did you resolve that?** Trim before mapping aliases, then require agreement with store, customer and rider city on live rows.
13. **What aliases matter?** BLR and Bangalore map to Bengaluru, Bombay to Mumbai, Gurgaon to Gurugram and Hyd to Hyderabad.
14. **Why use two timestamp rules?** Legacy POS uses Z and app timestamps are local. Duplicate events align after adding 330 minutes only to legacy times.
15. **Give a launch boundary example.** 27 September 18:30 UTC is 28 September midnight IST and qualifies.
16. **Does 04:00 count?** It is day. The interval ends just before 04:00.
17. **How many UTC rows?** 102,224 including tests, cancellations, refunds and copies.
18. **Why was exact deduplication insufficient?** Only 1,133 redundant rows match literally. Another 2,569 agree after normalizing times, labels and source metadata.
19. **How many rows survive deduplication?** 336,547 from 340,249 raw rows.
20. **What happens on conflicting normalized IDs?** The build stops for inspection. No arbitrary winner enters the database.
21. **Why do 917 flagged rows become 900 exclusions?** Seventeen copies were already counted in deduplication.
22. **What happened to missing customers?** All 917 raw missing references are test rows. Live foreign keys are validated.
23. **How many unique non-test cancellations?** 8,661. They incur no modeled delivered-order costs.
24. **Why preserve blank promotions?** Absence of a promo label does not invalidate an otherwise complete transaction.
25. **Were any discounts higher than a positive basket?** Yes, 171 raw rows. They were test records.
26. **How did you match refunds?** Strip terminal -R on credit IDs, validate the parent and sum credit magnitudes per parent.
27. **Why aggregate before joining?** Several credits could otherwise duplicate the sale and inflate GMV and cost.
28. **Why do 36 late credits matter?** They post after 22 November but reduce their original sales. Their dates must not extend the operating calendar.
29. **How did you check for orphan refunds?** A left join from credits to sales must find every parent with matching customer, store and rider.
30. **How does the independent check differ?** It retains the last raw ID, derives city from store, uses timezone-aware conversion, adds suffixes to sales and subtracts fixed cost at aggregate level.

## SQL and economics

31. **What does Q1 count?** All 316,981 fact rows across 16 weeks, including delivered orders later credited.
32. **What is the post-launch denominator?** 144,383 day plus 29,343 night orders, or 173,726.
33. **How is Q2 ranked?** Sum gross less linked refunds per city, then sort descending. Bengaluru leads at INR 32,123,771.74.
34. **How does Q3 work?** Average an integer night indicator and multiply by 100 to get 16.89%.
35. **Why use gross AOV?** The official question specifies gross basket value. Night averages INR 475.08 and day INR 575.30.
36. **What is punctuality?** Delivered minutes at or below promised minutes. Night reaches 80.31% and day 66.58%.
37. **What is net revenue?** Take 22% of gross less discount and add the entire delivery fee.
38. **Why not subtract credits again?** They reduce net GMV. The given revenue definition separately specifies gross less discount plus the fee treatment.
39. **Give a worked hypothetical order.** INR 500 gross, 50 discount and 25 fee yield 124 revenue. Subtract 58 rider and 7 packing for 59 before store cost. At 46 orders the fixed share is 50, leaving 9.
40. **How is hourly cost applied?** Join the IST placement hour to exactly one tariff row. Each midnight-window hour costs INR 58.
41. **How many store-nights?** Sixteen enabled stores times 56 nights equals 896 at INR 2,300 each.
42. **What if an enabled store is empty?** Keep a negative INR 2,300 ledger entry with a null order ID. None were empty in this extract.
43. **How did you test that edge?** An isolated day-only fixture leaves all 16 stores empty, with a total INR 36,800 expense and undefined night CM per order.
44. **Why COUNT(order_id) instead of COUNT(*)?** Only matched sale IDs should contribute to the denominator when idle rows exist.
45. **How do you reconcile Q6?** Night pre-fixed contribution INR 1,429,286.57 minus INR 2,060,800 yields a loss of INR 631,513.43.
46. **Which market is worst?** Hyderabad per order at negative INR 52.14. Gurugram loses the largest total.
47. **How is repeat calculated?** Count night deliveries per buyer. Of 8,968 buyers, 7,687 had two or more, or 85.72%.
48. **What does refund rate measure?** Total credit magnitude divided by gross sales, 2.72% at night and 1.81% by day.
49. **How do you estimate break-even?** Divide INR 2,300 by local pre-fixed contribution per order. Bengaluru needs about 46.6 orders versus 45.0 observed.
50. **What could invalidate break-even?** Changes to basket mix, staffing capacity, rider tariffs, fee behavior or service quality.

## Experiment and customers

51. **What was randomized?** Customer eligibility for free night delivery from launch.
52. **How large are the groups?** 21,098 free and 20,902 control, all assigned on launch day.
53. **Why test sample ratio?** A major departure from the expected half split could indicate assignment or data loss. Chi-square p is 0.339.
54. **What other balance checks matter?** City independence p is 0.492 and baseline frequency p is 0.826. Neither guarantees valid randomization.
55. **Was exposure consistent?** All observed free night sales have zero fee. All observed control night sales have INR 25. Unobserved checkout exposure is unknown.
56. **What is intention to treat?** Analyze every assigned user by their original assignment, including nonbuyers.
57. **How does Q12 preserve zeros?** Start from assignment, left join night orders with the condition in ON, then count matched IDs per user.
58. **How large was the frequency effect?** Free averaged 0.746706 versus 0.650129 control. Difference 0.096577 and relative lift 14.85%.
59. **How do you compute relative lift?** Divide the free mean by the control mean, subtract one and multiply by 100.
60. **Did conversion change convincingly?** The estimate is +0.353 percentage points. The interval spans roughly -0.431 to +1.137 points.
61. **What hypothesis is tested?** Equal arm means versus a two-sided difference. For AOV the estimand is a ratio in each arm.
62. **Why Welch?** It allows unequal user-level variances and group sizes. Large samples support the approximation for skewed counts.
63. **Why avoid treating orders as independent?** Frequent shoppers generate correlated rows. Assignment and analysis should align at customer level.
64. **How is AOV uncertainty estimated?** Use per-user gross minus arm AOV times user orders, divided by arm mean orders. Combine arm variances of these influence values.
65. **What is the AOV result?** About INR 0.99 higher with a 95% interval from -4.21 to +6.19. Strong basket growth is unsupported.
66. **What is the economic effect?** Night contribution before fixed cost falls INR 12.48 per assignee, with 95% interval -14.16 to -10.80.
67. **Why separate allocated contribution?** Higher volume assigns more shared costs to treatment without changing the actual store bill.
68. **What is the novelty test?** For each user subtract early weekly frequency from late weekly frequency, then compare those changes between arms.
69. **How large is the decay?** The weekly gap fell by about 0.0119 orders per user from the first four weeks to the last four.
70. **Does a week-eight near-zero lift prove equivalence?** No. Equivalence needs a meaningful tolerance and a suitable test.
71. **Could daytime gains compensate?** Combined post-launch pre-fixed contribution is about INR 7.47 lower per free assignee. This secondary comparison is exploratory.
72. **Did repeat buyers shop more by day?** Their mean fell from 3.473 to 3.441 daytime orders per eight weeks.
73. **Why avoid a causal claim about night use?** Buyers self-select after launch. There is no randomized no-service comparison.
74. **What is the retention limitation?** Late adopters have fewer opportunities to return. A second order is a proxy for repeat behavior, not sustained loyalty.
75. **What can go wrong statistically?** Interference through shared delivery capacity, multiple testing, short follow-up and incomplete visibility of exposure.

## Forecast, dashboard and defense

76. **What does the forecast predict?** Delivered night volume for four weeks starting 23 November, conditional on the observed operating policy.
77. **How did you prevent leakage?** Train on 28, 35, 42 and 49 days and score only the next week in each fold.
78. **What won?** Additive seven-day seasonal exponential smoothing with daily MAE about 17.31, ahead of last-week repetition at 18.64.
79. **Why identical weekly predictions?** The fitted seasonal model has no trend. A complete cycle sums to roughly 3,536 each week.
80. **What do the bands mean?** Resampled centered weekly deviations suggest about 3,406 to 3,814. Eight weeks cannot establish calibrated coverage.
81. **What does Operations filter?** City, day or night, post-launch week, arm and store. Buyer repeat is recomputed for the selected rows.
82. **Why keep the experiment page separate?** Filtering on a purchased store could exclude nonbuyers and break assignment balance.
83. **How does chat work?** TF-IDF ranks supported phrases, picks a reviewed SQL statement and displays the matched question, result, meaning and SQL.
84. **How is SQL constrained?** No user text enters a query. Only fixed analytical statements run on a read-only connection with external access disabled.
85. **What happens without an API key?** Retrieval runs locally and needs no credentials.
86. **What did the tests verify?** Raw-to-SQL parity, boundary times, financial conservation, empty stores, user denominators, chat and the Streamlit interface.
87. **What did AI get wrong?** The first alias normalization missed trailing spaces. A dimension comparison exposed it before the results were accepted.
88. **What should you show live?** Filter Bengaluru nights, drill into a store, open the experiment intervals and ask for the worst city by margin.
89. **What next experiment would you run?** Randomize comparable catchments to reduced or existing coverage. Monitor total contribution and service spillovers.
90. **What would reverse the recommendation?** Sustained positive contribution after avoidable costs and credible incremental customer value without service deterioration.
