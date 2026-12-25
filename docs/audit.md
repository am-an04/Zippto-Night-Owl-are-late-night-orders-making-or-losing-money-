# Implementation audit • India AI Open / Round 2
Local evidence only. Every core row requires working public links. No answer key supplied.

|Requirement|Available|Local implementation|Evidence to inspect|Open issue|
|---|---:|---|---|---|
|M1 quality|12|Normalize, reconcile, preserve exceptions|outputs/quality.csv, dictionary.csv, tests|Source anomalies remain flagged|
|M2 economics|18|Calendar and order ledger|outputs/city_band.csv, tests|Unmeasured overhead|
|M3 answers|20|SQL plus independent recomputation|outputs/answers.csv, sql, tests|Official comparison pending|
|M4 experiment|20|Customer ITT and weekly checks|outputs/effects.csv, weekly.csv|Eight weeks only|
|M5 dashboard|12|Streamlit filters and drill-down|app.py, tests|Incognito check pending|
|M6 memo|10|Decision, evidence, risks|reports/CFO.pdf|Publish report|
|M7 AI judgment|8|Corrections and checks|docs/verification.md|Personal walkthrough|
|Bonus|up to 30 combined|Day cohorts, demand, chat|outputs, src, app.py|Limited history and language coverage|
|Submission|—|Local package|README.md|Public repo, live app, report link and personal certification outstanding|
|Walkthrough|50% overall|Preparation guide|docs/interview.md|Candidate's own 20-minute interview|
Project score capped at 100. Remaining 50% of overall result comes from project scoring.
