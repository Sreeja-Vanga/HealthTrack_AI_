"""Build/extend the local knowledge base.  Run from backend/:
    python -m rag.ingest --topics            # MedlinePlus Health Topics for every unsupported symptom (needs internet)
    python -m rag.ingest --term "back pain"  # one MedlinePlus search
    python -m rag.ingest --url https://www.nhs.uk/conditions/back-pain/ --topic "Back pain"
    python -m rag.ingest --stats"""
import argparse
from nlp.lexicon import UNSUPPORTED_PHRASES
from rag import sources, store

def main():
    a = argparse.ArgumentParser(); a.add_argument("--topics", action="store_true"); a.add_argument("--term"); a.add_argument("--url"); a.add_argument("--topic"); a.add_argument("--stats", action="store_true")
    n = a.parse_args(); added = 0
    if n.term: added += store.add([p for p in sources.fetch_medlineplus(n.term) if store.relevant(p, n.term)])
    if n.url: added += store.add(sources.fetch_page(n.url, n.topic or n.url))
    if n.topics:
        for s in UNSUPPORTED_PHRASES:
            try:
                got = [p for p in sources.fetch_medlineplus(s) if store.relevant(p, s)]; added += store.add(got); print(f"{s}: {len(got)} passages")
            except Exception as e: print(f"{s}: failed ({e})")
    items = store.load(); print(f"added {added}; corpus now {len(items)} passages from {len({p['url'] for p in items})} pages at {store.corpus_path()}")
if __name__ == "__main__": main()
