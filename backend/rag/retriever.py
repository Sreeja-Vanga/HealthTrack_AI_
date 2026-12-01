"""Retrieve source-cited passages for symptoms the XGBoost model does not support."""
import logging, os
from rag import store, sources
log = logging.getLogger(__name__)

def _public(p):
    return {k: p.get(k) for k in ("title", "publisher", "url", "text", "licence", "retrieved_at", "relevance")}

def live_enabled(): return os.getenv("RAG_LIVE_FETCH", "1") == "1"

def retrieve(symptom, k=3):
    """Returns {symptom, found, passages, error}. Never invents text; empty passages => caller shows NOT_FOUND."""
    err = None
    hits = store.search_local(symptom, k)
    if not hits and live_enabled():
        try:
            store.add([p for p in sources.fetch_medlineplus(symptom) if store.relevant(p, symptom)])
            hits = store.search_local(symptom, k)
        except Exception as e:                    # offline, timeout, bad XML...
            log.warning("live MedlinePlus lookup failed for %s: %s", symptom, e); err = "Live source lookup was unavailable."
    return {"symptom": symptom, "found": bool(hits), "passages": [_public(h) for h in hits],
            "message": None if hits else store.NOT_FOUND, "error": err}
