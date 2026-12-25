# Data model and decision register

```mermaid
erDiagram
  CUSTOMERS ||--|| EXPERIMENT_ASSIGNMENT : receives
  CUSTOMERS ||--o{ FACTS : buys
  STORES ||--o{ FACTS : fulfills
  RIDERS ||--o{ FACTS : carries
  COST_RIDER_BY_HOUR ||--o{ FACTS : prices
  DELIVERED ||--o{ REFUNDS : parent
  DELIVERED ||--|| FACTS : enrich
  STORES ||--o{ NIGHTS : enables
  CALENDAR ||--|{ NIGHTS : schedules
  NIGHTS o|--o{ FACTS : allocates
```

The archive has nine members. README.md supplies context, questions.md defines scope, cost_sheet.json supplies three numeric parameters. The six CSV profiles, inferred source types, cardinalities, small vocabularies and missing counts are in outputs/dictionary.csv. Orders span 3 August to 22 November 2026 locally. Refund posting extends to 23 November. Signup spans 30 June 2025 to 3 August 2026. Every assignment is dated 28 September 2026.

|Field or key|Meaning and decision|
|---|---|
|order_id, status|Transaction key after normalization. Delivered sale IDs stay distinct from refund transaction IDs. Test flag overrides status.|
|customer_id, store_id, rider_id|Join to unique dimension keys. City consistency checked after normalization. Unknown test customers stay in excluded.|
|city|Trim then map aliases and case. Use store city independently in verification.|
|source_system, created_at, placed|Legacy Z is UTC. App strings lack offsets. Treat app as local based on identical duplicate events across systems. Store normalized naive IST.|
|gmv, discount, delivery_fee, promo_code|Gross INR, goods discount, fee and optional promotion label. A blank code is never a reason to remove a sale.|
|promised_minutes, delivered_minutes|Delivery target and elapsed time. Equality qualifies.|
|is_test, signup_date|Exclude flagged transactions. Check each real delivery follows signup.|
|assigned_at, experiment_group|Launch assignment, retained even for users with no orders. Missing customer IDs in raw tests are excluded before analysis.|
|night_enabled, hour, rider_cost_per_order|Static store flag and hour key 0–23 in IST. Apply supplied INR rate at placement.|
|parent, refund, net_gmv|Strip terminal -R on credit IDs. Check parent keys and amounts. Sum positive credit magnitudes against each original sale. Net GMV equals gross less these magnitudes.|
|dt, wk, hr, band|Local date, relative week (1 starts launch), hour and Night or Day. Post restricts to weeks 1–8.|
|fixed, n, allocated|Cost per store-date, deliveries at that store-night, cost share. Zero-volume dates post costs separately.|
|revenue, rider, pack, variable_cm, cm|22% of discounted goods plus fee, hourly tariff, packaging, contribution before and after fixed allocation. The brief gives no extra refund deduction in revenue.|
|punctual, sale|Promise met flag and dashboard marker for actual deliveries. Idle rows never count as purchases.|

## Analytical choices

- Use 56 post dates through last delivery, not the last refund. Treat launch as inclusive. No pre-launch nights survived checks.
- Resolve conflicts only when normalized content agrees. Fail closed on new archive, conflicting transactions, missing live keys, invalid amounts or unmatched refunds. Raw files stay untouched. Exact copies and equivalent source variants are overlapping audit concepts with total copies.
- Use the website's random-half statement for the expected split. Treat customer assignment as stable. Conversion means one or more delivered night orders. There are no session denominators. Use pre-fixed contribution for the randomized policy decision. Within-arm shared costs are accounting allocations only.
- Compare daytime frequency over equal windows. Separate the randomized fee effect from the self-selected night cohort. No untreated market identifies opening impact.
- Scenario volumes preserve observed mix and capacity. A weekly block represents an entire week. Resampling eight historical blocks does not capture policy breaks.
- Website controls scoring and publication. It mentions five days and lists 21–27 December. Preserve genuine timestamps and use the stated deadline. The user prompt describes a shared refund ID, but the supplied suffix is required to implement the official link. No raw-data republication permission is stated.
