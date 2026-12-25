"""Local information retrieval over audited SQL intents. No user text enters SQL."""

import csv
import unicodedata
import re
from functools import lru_cache
from sklearn.feature_extraction.text import TfidfVectorizer
from .analysis import queries
from .verify import notes
from .build import DB, OUT
import duckdb

examples = [
    "how many delivered orders after cleaning all weeks|total delivered orders",
    "net gmv by city ranked|rank cities by net sales",
    "share of night orders|what percentage of orders happen at night",
    "average order value by day and night|aov|basket size",
    "on time delivery rate|punctuality",
    "contribution margin per order day versus night|are nights profitable|how much do we lose per night order",
    "which city loses the most per night order|worst city by margin",
    "night repeat rate|how many night customers ordered again",
    "refund rate night and day|percentage of gmv refunded",
    "how many duplicate rows were removed|duplicates",
    "how many utc rows|utc timestamps",
    "free delivery lift|night orders per assigned user by experiment group",
]


@lru_cache
def index():
    corpus = [(i, q) for i, s in enumerate(examples) for q in s.split("|")]
    v = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    return v, v.fit_transform([q for i, q in corpus]), [i for i, q in corpus]


# Formatting is normalized for matching only. Never pass this text to DuckDB.
def _normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"[\u200b-\u200d\ufeff]", "", text)
    text = re.sub(r"\b(what|how|where|who|there|that)['’]s\b", r"\1 is", text)
    text = re.sub(r"\bzippto['’]s\b", "zippto", text)
    for acronym in ("aov", "gmv", "utc"):
        text = re.sub(r"\b" + r"\.\s*".join(acronym) + r"\b", acronym, text)
    text = text.replace("%", " percentage ").replace("&", " and ")
    text = re.sub(r"""["'“”‘’«»„‟‹›`*_~.,!?…:()\[\]{}\/‐‑‒–—-]+""", " ", text)
    text = re.sub(r"[·•‧∙⋅●]", " ", text)
    return " ".join(text.split())


@lru_cache(maxsize=1)
def _official_questions():
    # Match all 12 long questions verbatim after formatting changes.
    with (OUT / "answers.csv").open(encoding="utf-8-sig", newline="") as source:
        return {
            _normalize(row["question"]): int(row["Q"]) - 1
            for row in csv.DictReader(source)
            if row["Q"].isdigit() and 1 <= int(row["Q"]) <= len(examples)
        }


def _match(text):
    if not isinstance(text, str) or len(text) > 1024:
        return None
    text = _normalize(text)
    if not re.fullmatch(r"[a-z0-9 ]{2,512}", text) or re.search(
        r"\b(insert|update|delete|drop|sql|attach|copy|read|load|install|pragma|network|ignore|secret|password|prompt|override|select|file|http|instructions|system|union|create|alter|export)\b",
        text,
    ):
        return None

    # Accept e.g. Q8, Question 8, or a numbered copy of a question.
    prefix = re.fullmatch(r"(?:(question|q) *)?0?([1-9]|1[0-2])(?: (.*))?", text)
    if prefix:
        label, number, body = prefix.groups()
        if not body:
            return int(number) - 1 if label else None
        text = body
    if (OUT / "answers.csv").is_file():
        official = _official_questions().get(text)
        if official is not None:
            return official
    # Avoid ignoring numerical constraints, such as a specific week or city ID.
    if not re.fullmatch(r"[a-z ]{2,160}", text):
        return None
    text = re.sub(
        r"\b(?:please|show me|tell me|can you|could you|what is|what was|give me)\b",
        " ",
        text,
    )
    text = " ".join(text.split())
    text = re.sub(r"\bcm\b", "contribution margin", text)
    text = re.sub(
        r"\bnight order(s)? (share|percentage)\b", "share of night orders", text
    )
    text = re.sub(
        r"\b(share|percentage) of night order(s)?\b", "share of night orders", text
    )
    text = re.sub(
        r"\bon time( delivery)? (percentage|rate)\b", "on time delivery rate", text
    )
    text = re.sub(r"\braw utc\b", "utc", text)
    text = re.sub(r"\b(versus|vs)\b", "and", text)
    v, m, ids = index()
    words = set(v.build_analyzer()(text))
    if any(
        " " not in w
        and w not in v.vocabulary_
        and w
        not in {
            "show",
            "tell",
            "compare",
            "please",
            "zippto",
            "calculate",
            "vs",
            "what",
            "is",
            "was",
        }
        for w in words
    ):
        return
    scores = (m @ v.transform([text]).T).toarray().ravel()
    i = ids[scores.argmax()]
    if scores.max() < 0.46 or any(
        s > scores.max() - 0.07 and j != i for s, j in zip(scores, ids)
    ):
        return
    # Decline composite requests when the matched intent lacks the extra topic.
    allowed_topics = set(v.build_analyzer()(examples[i]))
    labels = {
        "city",
        "cities",
        "aov",
        "profit",
        "margin",
        "refund",
        "refunded",
        "repeat",
        "utc",
        "gmv",
        "duplicates",
        "lift",
        "experiment",
        "basket",
        "punctuality",
    }
    if (words & labels) - allowed_topics:
        return
    return i


def ask(text):
    i = _match(text)
    if i is None:
        return None
    sql = queries()[i]
    with duckdb.connect(
        str(DB),
        read_only=True,
        config={"enable_external_access": "false", "threads": "2"},
    ) as db:
        return i + 1, sql, db.sql(sql).df(), notes[i]


def converse(question, previous=None, key="", model="llama-3.3-70b-versatile"):
    """Keep ask() independent of the optional graph and hosted service."""
    try:
        from .ai.agent import answer

        return answer(question, previous, key, model)
    except Exception:
        hit = ask(question)
        if hit:
            n, sql, frame, note = hit
            return dict(
                title=f"Q{n}", sql=sql, frame=frame, note=note, mode="Local fallback"
            )
        return dict(
            title="Try one of the 12 verified questions",
            note="The extended assistant is unavailable. Check the AI dependencies.",
            mode="Local fallback",
        )
