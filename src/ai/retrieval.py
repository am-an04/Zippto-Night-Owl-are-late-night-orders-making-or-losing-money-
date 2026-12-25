"""In-memory local retrieval. No external embedding calls or downloaded models."""

from functools import lru_cache
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from ..build import ROOT


def passages():
    from pypdf import PdfReader

    for filename, first, last in [("CFO.pdf", 1, 1), ("Night-Owl.pdf", 2, 6)]:
        path = ROOT / "reports" / filename
        if not path.exists():
            continue
        for i, page in enumerate(PdfReader(path).pages[first - 1 : last], first):
            text = " ".join((page.extract_text() or "").split())
            for start in range(0, len(text), 610):
                chunk = text[start : start + 760]
                if len(chunk) > 45:
                    yield f"{filename} · page {i}", chunk
    for name in ["verification.md", "model.md"]:
        path = ROOT / "docs" / name
        if path.exists():
            for line in path.read_text(encoding="utf8").splitlines():
                if len(line) > 55:
                    yield "docs/" + name, line.strip("| ").replace("|", " · ")[:760]


@lru_cache(maxsize=1)
def build_index():
    chunks = list(passages())
    encoder = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), max_features=6000, sublinear_tf=True
    )
    vectors = encoder.fit_transform([s for _, s in chunks]).toarray().astype("float32")
    try:
        import faiss

        idx = faiss.IndexFlatIP(vectors.shape[1])
        idx.add(vectors)
    except (ImportError, OSError):
        idx = None
    return encoder, idx, vectors, chunks


def retrieve(question, topic):
    hints = {
        "forecast": "forecast weekly demand smoothing error",
        "policy": "paid pilot waiver risks contribution",
        "experiment": "experiment confidence waiver conversion assignment",
        "quality": "cleaning duplicates refunds",
        "ai": "AI verification errors mistakes",
        "customers": "repeat daytime selection buyers",
        "paid": "fee waiver control",
        "scenario": "cost contribution rider",
    }
    encoder, idx, vectors, chunks = build_index()
    q = (
        encoder.transform([question + " " + hints.get(topic, "")])
        .toarray()
        .astype("float32")
    )
    if idx is not None:
        scores, indices = idx.search(q, len(chunks))
        pairs = zip(indices[0], scores[0])
    else:
        scores = vectors @ q[0]
        pairs = ((i, scores[i]) for i in scores.argsort()[::-1])
    wanted = {
        "forecast": "page 6",
        "policy": "CFO.pdf",
        "ai": "verification.md",
        "experiment": "page 4",
        "customers": "page 5",
        "quality": "page 2",
    }
    found = []
    for i, score in pairs:
        name, chunk = chunks[i]
        if score > 0.045:
            found.append((name, chunk))
    if topic in wanted:
        found.sort(key=lambda item: wanted[topic] not in item[0])
    return found[:3]
