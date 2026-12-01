"""Optional local LLM (Ollama). Entirely optional: with no OLLAMA_MODEL, or if Ollama is unreachable, returns None
and the UI shows the retrieved passages and source links only. No cloud keys are ever used."""
import json, os, urllib.request

def available(): return bool(os.getenv("OLLAMA_MODEL"))

def summarize(symptom, passages):
    if not available() or not passages: return None
    ctx = "\n\n".join(f"[{i+1}] {p['publisher']} - {p['title']}: {p['text']}" for i, p in enumerate(passages))
    prompt = (f"Using ONLY the numbered passages below, write 2-3 plain-language sentences about the symptom '{symptom}'. "
              "Do not add facts that are not in the passages. Do not diagnose. Cite passage numbers like [1]. "
              "If the passages do not answer, reply exactly: INSUFFICIENT.\n\n" + ctx)
    try:
        req = urllib.request.Request(os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/generate", method="POST",
                                     data=json.dumps({"model": os.environ["OLLAMA_MODEL"], "prompt": prompt, "stream": False}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=int(os.getenv("OLLAMA_TIMEOUT", "30"))) as r:
            text = (json.loads(r.read()).get("response") or "").strip()
    except Exception:
        return None
    return None if not text or "INSUFFICIENT" in text else text
