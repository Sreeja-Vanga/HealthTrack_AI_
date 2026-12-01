"""Local passage store (JSONL) + retrieval. Default: TF-IDF (no downloads). Optional: ChromaDB (RAG_BACKEND=chroma)."""
import json, os, re, threading
from pathlib import Path
from nlp.lexicon import SUPPORTED_PHRASES, UNSUPPORTED_PHRASES

_lock = threading.Lock()
NOT_FOUND = ("We couldn't find reliable information about this symptom in our available medical sources. "
             "Please consult a qualified healthcare professional.")

def corpus_path():
    return Path(os.getenv("RAG_CORPUS", Path(__file__).parent / "corpus" / "passages.jsonl"))

def load():
    p = corpus_path()
    if not p.exists(): return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try: out.append(json.loads(line))
        except ValueError: continue
    return out

def add(passages):
    if not passages: return 0
    with _lock:
        have = {x["id"] for x in load()}; new = [x for x in passages if x["id"] not in have]
        if new:
            p = corpus_path(); p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a", encoding="utf-8") as f:
                for x in new: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return len(new)

def terms_for(symptom):
    """Words that must appear in a topic title/alt-title for it to count as relevant to this symptom."""
    names = {symptom.lower()} | {p for d in (SUPPORTED_PHRASES, UNSUPPORTED_PHRASES) for k, v in d.items() if k == symptom for p in v}
    toks = set()
    for n in names: toks |= {t for t in re.findall(r"[a-z]+", n) if len(t) > 3 and t not in ("pain", "problem", "problems", "feeling", "have", "hurts", "with")}
    return names, toks

def relevant(passage, symptom):
    names, toks = terms_for(symptom)
    head = " ".join([passage.get("title", "")] + passage.get("alt_titles", [])).lower()
    if any(n in head for n in names): return True
    gen = re.findall(r"[a-z]+", symptom.lower())
    return bool(toks) and sum(t in head for t in toks) >= max(1, min(2, len(toks))) and all(g in head for g in gen if len(g) > 3 and g not in ("pain",)) 

def _tfidf(passages, query, k):
    from sklearn.feature_extraction.text import TfidfVectorizer
    docs = [p["title"] + " " + p["text"] for p in passages]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit(docs + [query])
    import numpy as np
    sims = (vec.transform(docs) @ vec.transform([query]).T).toarray().ravel()
    idx = [i for i in np.argsort(sims)[::-1] if sims[i] > 0.02][:k]
    return [dict(passages[i], relevance=round(float(sims[i]), 3)) for i in idx]

def _chroma(passages, query, k):
    import chromadb
    cl = chromadb.PersistentClient(path=os.getenv("CHROMA_PATH", str(corpus_path().parent / "chroma")))
    col = cl.get_or_create_collection("healthtrack_passages")
    col.upsert(ids=[p["id"] for p in passages], documents=[p["title"] + ". " + p["text"] for p in passages],
               metadatas=[{"i": i} for i, _ in enumerate(passages)])
    res = col.query(query_texts=[query], n_results=min(k * 3, len(passages)))
    byid = {p["id"]: p for p in passages}
    return [dict(byid[i], relevance=round(1 - d, 3)) for i, d in zip(res["ids"][0], res["distances"][0]) if i in byid][:k]

def search_local(symptom, k=3):
    pool = [p for p in load() if relevant(p, symptom)]
    if not pool: return []
    query = symptom + " " + " ".join(sorted(terms_for(symptom)[0]))
    if os.getenv("RAG_BACKEND", "tfidf").lower() == "chroma":
        try: return _chroma(pool, query, k)
        except Exception: pass                      # fall back silently to TF-IDF
    return _tfidf(pool, query, k)
