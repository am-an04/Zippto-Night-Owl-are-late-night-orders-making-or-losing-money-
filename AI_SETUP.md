# Zippto Night Owl | Ask the data upgrade

This patch is for the reviewed Night Owl project. Preserve local customizations before merging. Stop Streamlit, extract into the existing project root beside run_pipeline.py and merge folders. Replace app.py, src/chat.py and requirements.txt. Keep the new requirements-ai.txt beside requirements.txt. Leave your database, reports, outputs, SQL and analytical modules in place. The dashboard change is confined to the Ask the data branch.

## Windows setup

Use PowerShell in the existing project with the virtual environment active.

```powershell
python -m pip install -r requirements.txt
python -m pip check
if (!(Test-Path .streamlit/secrets.toml)) {
    Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml
}
notepad .streamlit/secrets.toml
```

Create a key at [Groq Console](https://console.groq.com/keys). In the local file place it between the empty quotes. If the file already contains other settings, add both entries at the top, outside any TOML section. Keep the default model unless your account requires another supported chat model.

```toml
GROQ_API_KEY = ""
GROQ_MODEL = "llama-3.3-70b-versatile"
```

The app checks environment variables first. Keep .streamlit/secrets.toml ignored by Git. The supplied project .gitignore already lists it. Only the empty example belongs in a public repository. For Streamlit Community Cloud enter the two TOML lines in the app's Secrets settings. Restart after changing secrets. The existing dashboard and the original 12 SQL questions work without a key when the project dependencies and data are present.

```powershell
python -m pytest -q
python -m streamlit run app.py
```

Use the existing generated data and outputs. A fresh checkout needs the original data ZIP in data/ and a run of python run_pipeline.py before running the tests. The original pandas pin is preserved below Python 3.14 and the previously used pandas 2.3.3 is selected on Python 3.14. Local testing was on Python 3.12 on Linux. Windows and the live Groq service were not tested.

## Try the chat

1. Open Ask the data. The Groq explanations switch activates when the key is present. A visible "Groq · AI explanation" label confirms that a response was returned and accepted. If the service or model is unavailable the answer retains local evidence. Check the key, model availability, rate limits and connectivity if it stays in fallback mode.
2. Ask "Compare Mumbai and Bengaluru for week 5" followed by "What about week 6?" Check the bound parameters. Clear chat removes session history and scope.
3. Ask "Why is the forecast identical every week?" and expand the report excerpts. Ask "What mistakes did AI make?" for verification notes.
4. Ask "What if rider costs decrease by 20%?" The scenario holds volume and other costs fixed. Night is the default scenario period. "What happens if we remove free delivery?" extrapolates the control group across all assigned users with the full fixed store bill.
5. Turn off Groq explanations and try "Q7". The SQL answer remains available offline with the local database.

## What is sent and how it works

- LangGraph routes, calculates, retrieves and composes. State is scoped to the current Streamlit session. The last ten turns are displayed. A short follow-up can reuse the last supported scope. Chat does not inherit the Operations filters.
- Local normalized TF-IDF vectors and a FAISS inner-product index search CFO.pdf, Night-Owl.pdf, model.md and verification.md. No embedding API or model download is needed. This is lexical retrieval and can miss synonyms. Restart after changing source documents.
- With Groq enabled, LangChain sends the question, relevant excerpts, scope and aggregate evidence for an explanation. Some unmatched questions first use a separate classification request restricted to existing actions. No raw dataset, credentials or full conversation is included in the prompt. Never enter private information in chat. Public visitors can consume your API quota. Configure provider limits before sharing publicly.
- Only application-defined read-only DuckDB queries run. City, week and hour values are bound parameters. A model cannot submit SQL. Tables show computed figures. Generated text is screened for digits and certain unsafe patterns but can still misinterpret evidence. Verify scope, query and source before relying on it.
- The assistant covers the 12 official questions, supported aggregate comparisons, scenarios and project explanations. It is not an unrestricted query engine. Unrecognized questions may be declined or misclassified.
- The test suite uses mock Groq transport, including timeout and invalid response cases. It makes no paid API requests. The older project documentation describes the original fallback. This guide describes the updated chat.
