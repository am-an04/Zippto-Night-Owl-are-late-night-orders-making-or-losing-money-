## How AI was checked

Codex read the brief and archive, wrote the pipeline, SQL, statistical analysis, dashboard, tests, report and preparation material. This is an AI-generated implementation. The candidate still needs to review, reproduce and understand it before making any personal certification.

|Task|Initial approach and observed issue|Correction and check|Limit|
|---|---|---|---|
|City cleaning|Lowercasing and mapping aliases missed trailing spaces. The first check found 20,665 store-city discrepancies.|Trim first. Normalized store and rider mismatches fell to zero. Check customer presence separately because 917 test rows lack customer records.|Mapping is specific to this archive.|
|Copies|Exact equality found only 1,133 duplicates. That was incomplete.|Compare IDs after clock and city normalization. Remove 3,702 excess rows. A separate last-record calculation matches the SQL.|A changed input stops the build.|
|Refund link|The prompt implied a literal shared ID. The archive shows a suffix.|Strip -R only from refunds. Check the customer, store, rider, amount and parent. The independent check instead appends -R to sale IDs.|Refunds after the extract cannot be observed.|
|Database|The first DuckDB check used fetchone on a relation. That failed with the installed version.|Use execute for scalar checks. Rebuild and count distinct fact keys.|Versions are pinned.|
|Economics|A calendar is necessary even though all observed nights had orders.|Compare ledger results with direct subtraction of 56 nights per enabled store. A separate fixture with no night deliveries preserves all 16 costs.|Avoidable fraction unknown.|
|Experiment|AI proposed arm allocations and a frequency test.|Check denominator against both assignment counts, calculate pre-fixed contribution separately, compare early and late within person. All fee exposures agree.|No randomization of store opening.|
|Forecast|Compare three simple baselines with seasonal smoothing.|Rolling validation selects by held-out MAE. Check forecast starts after history and contains four weeks.|Only eight weekly blocks.|
|Report|Blank relative effects caused a mixed-type CSV formatting failure.|Parse empty numeric fields as missing while preserving the cohort named None. Inspect PDF pages and match source exhibits.|Narrative is specific to v1.1.|
|UI and assistant|Local retrieval selects SQL by similarity.|Streamlit AppTest exercises six views and a filtered store. Every listed example is matched to its expected SQL. Inputs never enter SQL.|No unrestricted language reasoning or public browser test.|

See outputs/tests.txt and outputs/rebuild.txt for local evidence. Independent here means different calculation methods, not an external reviewer or an official answer key.

## Personal Verification and Independent Judgment

### 1. Financial verification
I manually calculated the total night operating cost using
16 enabled stores, 56 nights and ₹2,300 per store-night.
The resulting ₹20,60,800 matched the analytical output.

### 2. Contribution margin verification
I independently divided total night contribution by total
night deliveries and verified the result of −₹21.52 per order.

### 3. Experiment verification
I recalculated the treatment lift using orders per assigned
user and confirmed the reported 14.85% increase.

### 4. Dashboard verification
I tested different filter combinations and checked whether
the displayed metrics matched the underlying results.

### 5. AI-generated code debugging
During local execution, I encountered a Windows access
violation while processing timestamps. I used Python's
faulthandler to identify the failing pandas operation and
investigated dependency compatibility.

### 6. Independent business reasoning
I reviewed whether increased order frequency justified
free delivery. Despite higher demand, contribution declined,
which supported the recommendation against blanket free delivery.
