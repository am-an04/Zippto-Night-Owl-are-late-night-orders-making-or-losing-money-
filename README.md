# Zippto Night Owl

India AI Open, Round 2 • Data Analyst (Build) • v1.1

**Decision.** End the blanket fee waiver and test a smaller paid network. Between 28 September and 22 November 2026, 29,343 night deliveries generated INR -631,513.43 of modeled contribution. The fee waiver lifted order frequency 14.85% but cost INR 12.48 of pre-fixed night contribution per assigned user. No market covered its full night cost. A paid pilot is a recommendation to test, not an estimate of what will happen after changing prices.

Start with [the report and one-page memo](reports/Night-Owl.pdf), [answers and queries](outputs/answers.md), [implementation audit](docs/audit.md), [AI review](docs/verification.md), [data model](docs/model.md) and [walkthrough guide](docs/interview.md).

## Windows 11 quick start

Extract the private package. In PowerShell inside the directory containing app.py use 64-bit Python 3.12. No activation or system database is required. Keep the original competition ZIP intact in data/. A public clone needs a separate download of [the organizer's archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) into data/ under its original name. The build verifies its SHA-256. Do not run Python with optimization flags because integrity checks use assertions.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_pipeline.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [localhost](http://localhost:8501). Stop the server with Ctrl+C before rebuilding, especially on Windows. On Linux or macOS replace the Windows interpreter path with .venv/bin/python. The two main commands in an activated environment are `python run_pipeline.py` and `python -m streamlit run app.py`. The pipeline also accepts --zip followed by an alternate path to the original archive. For tests keep the standard copy in data/. A fresh Linux Python 3.12 virtual environment was tested. Windows and cloud execution remain unverified.

## Architecture and evidence

1. src/build.py reads the archive without changing it, checks IDs, normalizes IST and city, links credits, and writes audit CSVs. sql/build.sql builds data/owl.duckdb. Rebuilds stage the database before replacing it. Clean records are available in delivered, refunds, facts and excluded. The ledger adds any idle costs.
2. src/analysis.py generates operating results, experiment comparisons, customer cohorts and rolling forecasts. src/verify.py executes sql/questions.sql and compares all 12 outputs with an independent raw pandas calculation. src/report.py produces both PDFs from validated exhibits. Narrative is written for this particular dataset.
3. app.py uses src/dashboard.py for the cached full ledger and local aggregate files for fixed-population pages. Operations filters recompute buyer repeat within the selection. The denominator for assigned-user order frequency follows city and arm only. Filtering weeks, stores and hour bands narrows outcomes. Arm comparisons retain observed cost shares. Idle costs have no arm or hour. Other pages keep their explicitly labeled populations to avoid conditioning treatment effects on shopping.
4. src/chat.py uses local TF-IDF retrieval. It accepts supported English questions, rejects unknown terms or low-confidence matches and displays the selected question, SQL and actual results. No API credentials, SQL interpolation or external language service. A paraphrase may be rejected or misclassified. Check the displayed question. SQL runs against read-only DuckDB with external access disabled. Only the 12 fixed queries are available.
5. tests/test_owl.py checks facts, assignment, cost conservation, a synthetic idle-night fixture, intervals, forecast chronology, dashboard interactions and query safety. Local run evidence is in outputs/rebuild.txt, tests.txt and health.txt.

To inspect results directly after building, run this in Python from the project root.

```python
import duckdb
from src.analysis import queries
with duckdb.connect("data/owl.duckdb", read_only=True) as db:
    for number, query in enumerate(queries(), 1):
        print(number, db.sql(query).df())
```

## Metrics and files

- Source profiles, cleaning counts and crosswalk are dictionary.csv, quality.csv and cities.csv under outputs/. Raw issue counts can overlap. Use the sequential reconciliation on report page 2.
- Night spans 00:00 inclusive to 04:00 exclusive IST. Week 1 starts 28 September. Net GMV deducts credits, while gross AOV uses original baskets. On time includes ties. Refund rate is credit value divided by gross GMV. Buyer repeat means at least two orders in scope.
- Revenue = 0.22 × (GMV − discount) + fee. Contribution subtracts hourly rider cost, INR 7 packaging and nightly INR 2,300 per enabled store. Always divide total contribution by total matched orders. See total, city_band, trend, hour, store, capacity, arm and sensitivity CSVs. Volume scenarios hold unit economics constant.
- arms.csv contains assignment counts. arm.csv contains allocated accounting results. effects and weekly compare free minus control. Conversion is a fraction, gross is INR per assignee, marginal is pre-fixed CM per assignee, allocated_cm includes shared costs. AOV is per order. Intervals are 95% and unadjusted. Very small p-values can underflow to zero. Read them as below numerical precision. See integrity, balance, cohorts and cohorts_by_arm CSVs.
- daily, folds, validation and forecast document chronological model selection. Forecast dates follow the dataset cutoff. Eight weeks of history and changing customer behavior limit extrapolation. No causal estimate of opening stores or long-term retention is available.

## Public deployment and submission checklist

The local download contains the private source dataset under data/. Never upload the entire package through the GitHub web uploader. The supplied page does not authorize raw republication. No secrets are needed. Review aggregate outputs before publishing. No competition entry has been sent.

- [ ] Review the generated work, reproduce it personally and correct any interpretation you cannot defend. Read docs/verification.md. The organizer allows AI tools but requires solo work and personal understanding. Only certify statements that are true.
- [ ] Create a fresh empty public GitHub repository after the 21 December unlock. From the extracted folder use the commands below. Substitute your real remote. Inspect staged paths and confirm data/, local environments and secrets are absent. Use genuine commits for further work across days. Never reconstruct or backdate history.

```powershell
git init -b main
git add .
git diff --cached --name-only
git commit -m "Build and validate Zippto Night Owl analysis"
git remote add origin YOUR_REAL_GITHUB_REMOTE
git push -u origin main
```

- [ ] On [Streamlit Community Cloud](https://share.streamlit.io/) connect GitHub, create an app from the public repository, choose main, app.py and Python 3.12. Deploy with public access. The first Operations or chat request downloads the official archive server-side if missing and builds DuckDB. Keep outputs/ and reports/ tracked. If the source URL fails, check organizer access and checksum. If cold-start memory or access blocks the build, deploy with the locally generated DB on a host supporting private persistent storage. Do not commit the DB. Cloud cold starts, internet access and memory limits have not been verified.
- [ ] Open the repository, dashboard and reports/Night-Owl.pdf on GitHub in a signed-out browser. Copy the actual public links. Page 1 is the CFO memo. Confirm the Night filter shows 29,343 deliveries, INR -21.52 per order and 85.72% repeat. Try a city, week, arm and store together. Check the chat and downloads.
- [ ] Use the three-line description below only after review. Submit by Sunday 27 December 2026, 11:59 PM IST. Links lock on submission. Keep the app reachable through 31 January 2027. The brief lists 100 core points and up to 30 bonus capped at 100. The walkthrough accounts for half the final result.

### Three-line description

Cleaned 16 weeks of Zippto transactions and independently checked 12 SQL answers against the original data.  
Measured night contribution by store and city, then tested free delivery across all 42,000 assigned customers.  
Built a Streamlit dashboard with cohort comparisons, a four-week demand forecast and a local question assistant.
