"""Local, dependency-light symptom extraction from free text (no API keys, no model downloads).

Pipeline: normalise -> clause split -> longest-phrase exact/synonym match -> compositional body-part+pain
rule -> typo (difflib) match -> TF-IDF char n-gram semantic match -> vague/ambiguous phrases.
Then negation, uncertainty, severity, duration, and duplicate/conflict detection.
Anything not certain is returned in `pending` so the user can confirm it. Nothing is guessed silently."""
import difflib, re
from functools import lru_cache
from nlp.lexicon import AMBIGUOUS, SUPPORTED_PHRASES, UNSUPPORTED_PHRASES, SYMPTOMS

MAX_TEXT = 2000
NEG_CUES = {"no", "not", "without", "never", "none", "denies", "denied", "deny", "negative", "nor", "isnt", "arent", "dont", "doesnt", "didnt",
            "havent", "hasnt", "wasnt", "werent", "cant", "wont", "free", "absence"}
NEG_PHRASES = [("no", "longer"), ("not", "any"), ("rule", "out"), ("ruled", "out")]
UNCERTAIN_CUES = {"maybe", "might", "perhaps", "possibly", "probably", "unsure", "guess", "seems", "seem", "apparently", "supposedly", "suspect"}
UNCERTAIN_PHRASES = [("not", "sure"), ("i", "think"), ("could", "be"), ("kind", "of"), ("sort", "of"), ("not", "certain"), ("i", "believe")]
CLAUSE_BREAK = re.compile(r"[.;!\n]+|\b(?:but|however|although|though|except|whereas|apart from)\b")
POSITIVE_STARTERS = {"a", "an", "some", "also", "i", "im", "have", "having", "has", "feel", "feeling", "with", "my", "been", "got", "plus", "had", "am", "experiencing", "getting"}
STOP = set("the a an and or of in on at to is are was were am be been i my me it its im with for from that this very really quite so some have has had feel feeling felt get got been being also still just bit lot much more less than then there here when while after before since about over under into out up down off again".split())
PAIN_WORDS = {"pain", "ache", "aches", "hurt", "hurts", "hurting", "sore", "discomfort", "cramp", "cramps", "painful", "aching", "tender", "stabbing", "throbbing"}
BODY_PARTS = {"head": "Headache", "chest": "Chest pain", "stomach": "Abdominal pain", "belly": "Abdominal pain", "abdomen": "Abdominal pain", "tummy": "Abdominal pain",
              "abdominal": "Abdominal pain", "back": "Back pain", "ear": "Earache", "tooth": "Toothache", "teeth": "Toothache", "eye": "Eye pain", "neck": "Neck pain",
              "throat": "Sore throat", "joint": "Joint pain", "joints": "Joint pain", "knee": "Joint pain", "knees": "Joint pain", "muscle": "Body aches", "muscles": "Body aches",
              "body": "Body aches"}
SEVERITY = {"mild": "mild", "mildly": "mild", "slight": "mild", "slightly": "mild", "minor": "mild", "little": "mild", "faint": "mild",
            "moderate": "moderate", "moderately": "moderate", "fairly": "moderate", "noticeable": "moderate",
            "severe": "severe", "severely": "severe", "terrible": "severe", "awful": "severe", "intense": "severe", "unbearable": "severe", "excruciating": "severe",
            "horrible": "severe", "extreme": "severe", "extremely": "severe", "worst": "severe", "crushing": "severe", "debilitating": "severe", "agonizing": "severe",
            "splitting": "severe", "violent": "severe", "serious": "severe"}
NUM_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "few": 3, "couple": 2, "several": 4, "half": 0.5}
UNIT_DAYS = {"minute": 1/1440, "hour": 1/24, "day": 1, "week": 7, "month": 30, "year": 365}
DUR_RE = re.compile(r"\b(?:for|over|past|last|about|around|nearly|almost|roughly|since|started|began)?\s*(?:the\s+)?(?:past\s+|last\s+)?"
                    r"(\d+(?:\.\d+)?|a|an|one|two|three|four|five|six|seven|eight|nine|ten|few|couple(?:\s+of)?|several|half\s+an?)\s*"
                    r"(minute|hour|day|week|month|year)s?(\s+ago)?\b")
SINCE_RE = re.compile(r"\b(since\s+(?:yesterday|this morning|last night|last week|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|all day|all night|overnight|this morning|last night|yesterday|today|for ages)\b")

def stem(t):
    if len(t) > 4 and t.endswith("ies"): return t[:-3] + "y"
    if len(t) > 4 and t.endswith(("ches", "shes", "sses", "xes")): return t[:-2]
    if len(t) > 3 and t.endswith("s") and not t.endswith(("ss", "us", "is")): return t[:-1]
    return t

def normalize(text):
    t = text.lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"(\w)'(\w)", r"\1\2", t)               # can't -> cant, don't -> dont
    t = t.replace("&", " and ").replace("/", " or ")
    return re.sub(r"[^a-z0-9.,;!?\n\- ]", " ", t)

def tokenize(clause):
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*|,|\?", clause.replace("-", " ") if False else clause)

@lru_cache(maxsize=1)
def _index():
    phrases = {}   # tuple(stemmed tokens) -> (canonical, supported, raw phrase)
    for table, sup in ((SUPPORTED_PHRASES, True), (UNSUPPORTED_PHRASES, False)):
        for canon, plist in table.items():
            for p in plist + [canon.lower()]:
                toks = tuple(stem(x) for x in re.findall(r"[a-z0-9]+", normalize(p)))
                phrases.setdefault(toks, (canon, sup, p))
    amb = {tuple(stem(x) for x in re.findall(r"[a-z0-9]+", normalize(k))): (k, v) for k, v in AMBIGUOUS.items()}
    by_len = sorted(phrases, key=len, reverse=True)
    flat = list(phrases)
    texts = [" ".join(p) for p in flat]
    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(texts)
    return {"phrases": phrases, "amb": amb, "by_len": by_len, "flat": flat, "texts": texts, "vec": vec, "mat": vec.transform(texts)}

def is_supported(name): return name in SYMPTOMS

def _clauses(norm):
    out, pos = [], 0
    parts = CLAUSE_BREAK.split(norm)
    for p in parts:
        toks = [stem(t) if t not in (",", "?") else t for t in re.findall(r"[a-z0-9]+|,|\?", p)]
        raw = [t for t in re.findall(r"[a-z0-9]+|,|\?", p)]
        if toks: out.append((toks, raw))
    return out

def _find_mentions(toks):
    ix = _index(); used = [False] * len(toks); found = []
    def free(i, n): return not any(used[i:i + n])
    for plen in sorted({len(p) for p in ix["phrases"]}, reverse=True):
        for i in range(len(toks) - plen + 1):
            tup = tuple(toks[i:i + plen])
            if tup in ix["phrases"] and free(i, plen):
                canon, sup, raw = ix["phrases"][tup]
                for k in range(i, i + plen): used[k] = True
                found.append(dict(start=i, end=i + plen, name=canon, supported=sup, method="exact" if raw == canon.lower() else "synonym", confidence=1.0, matched=" ".join(tup)))
    # compositional: body part + pain word within 4 tokens (e.g. "my belly really hurts")
    for i, t in enumerate(toks):
        if used[i] or t not in BODY_PARTS: continue
        for j in range(max(0, i - 4), min(len(toks), i + 5)):
            if j != i and not used[j] and toks[j] in PAIN_WORDS | {stem(w) for w in PAIN_WORDS}:
                a, b = sorted((i, j)); name = BODY_PARTS[t]
                for k in (a, b): used[k] = True
                found.append(dict(start=a, end=b + 1, name=name, supported=is_supported(name), method="semantic", confidence=0.9, matched=" ".join(toks[a:b + 1])))
                break
    # typo + TF-IDF semantic over still-uncovered content tokens
    for n in (3, 2, 1):
        for i in range(len(toks) - n + 1):
            seg = toks[i:i + n]
            if not free(i, n) or any(s in STOP or s in (",", "?") or s.isdigit() or len(s) < 4 for s in seg): continue
            cand = " ".join(seg); best = (0, None)
            for k, txt in enumerate(ix["texts"]):
                if abs(len(txt) - len(cand)) > 3: continue
                r = difflib.SequenceMatcher(None, cand, txt).ratio()
                if r > best[0]: best = (r, ix["flat"][k])
            if best[0] >= 0.82 and best[1]:
                canon, sup, _ = ix["phrases"][best[1]]
                for k in range(i, i + n): used[k] = True
                found.append(dict(start=i, end=i + n, name=canon, supported=sup, method="fuzzy", confidence=round(best[0], 2), matched=cand))
    return found, used

def _semantic(toks, used):
    """TF-IDF char n-gram similarity for leftover content words; always requires confirmation."""
    ix = _index(); found = []
    import numpy as np
    for i, t in enumerate(toks):
        if used[i] or t in STOP or t in (",", "?") or t.isdigit() or len(t) < 5: continue
        v = ix["vec"].transform([t]); sims = (ix["mat"] @ v.T).toarray().ravel()
        k = int(np.argmax(sims))
        if sims[k] >= 0.55:
            canon, sup, _ = ix["phrases"][ix["flat"][k]]
            used[i] = True
            found.append(dict(start=i, end=i + 1, name=canon, supported=sup, method="semantic", confidence=round(float(sims[k]), 2), matched=t))
    return found

def _ambiguous(toks, used):
    ix = _index(); found = []
    for plen in sorted({len(p) for p in ix["amb"]}, reverse=True):
        for i in range(len(toks) - plen + 1):
            tup = tuple(toks[i:i + plen])
            if tup in ix["amb"] and not any(used[i:i + plen]):
                for k in range(i, i + plen): used[k] = True
                raw, opts = ix["amb"][tup]
                found.append(dict(start=i, end=i + plen, name=None, options=list(opts), method="ambiguous", confidence=0.4, matched=" ".join(tup), supported=None))
    return found

def _negated(toks, m):
    """True when a negation cue precedes the mention within the clause and the scope has not been broken."""
    i = m["start"]
    for j in range(i - 1, max(-1, i - 8), -1):
        t = toks[j]
        if t in NEG_CUES or (j + 1 < len(toks) and (t, toks[j + 1]) in NEG_PHRASES) or (j > 0 and (toks[j - 1], t) == ("no", "longer")):
            # scope break: comma/"and" followed by a positive starter between cue and mention
            for k in range(j + 1, i):
                if toks[k] in (",", "and") and k + 1 < i and toks[k + 1] in POSITIVE_STARTERS: return False
            return True
        if t in ("or", "nor", "and", ",") or t in STOP or t in SEVERITY or t in ("any", "of", "history", "signs", "sign", "symptoms", "symptom", "complaint"): continue
        if j < i - 4: break
    # post-position: "fever: none" / "fever absent"
    if i + (m["end"] - m["start"]) < len(toks) and toks[m["end"]] in ("absent", "none", "denied", "negative", "resolved"): return True
    return False

def _uncertain(toks, m):
    i = m["start"]; win = toks[max(0, i - 6):i]
    if "," in win: win = win[len(win) - win[::-1].index(","):]      # a comma ends the hedge's scope
    if any(t in UNCERTAIN_CUES for t in win): return True
    if any((a, b) in UNCERTAIN_PHRASES for a, b in zip(win, win[1:])): return True
    return m["end"] < len(toks) and toks[m["end"]] == "?" or (m["end"] + 1 < len(toks) and toks[m["end"]] in ("maybe", "perhaps", "possibly"))

def _severity(toks, m):
    for j in list(range(m["start"] - 1, max(-1, m["start"] - 4), -1)) + list(range(m["end"], min(len(toks), m["end"] + 3))):
        if toks[j] in SEVERITY: return SEVERITY[toks[j]]
        if j + 1 < len(toks) and toks[j] in ("really", "very", "so", "pretty") and toks[j + 1] == "bad": return "severe"
        if toks[j] == "bad" and j > 0 and toks[j - 1] in ("really", "very", "so", "pretty"): return "severe"
    return None

def _duration(clause_text):
    m = DUR_RE.search(clause_text)
    if m:
        num, unit, ago = m.group(1), m.group(2), m.group(3)
        n = re.sub(r"\s+of$", "", num.strip()); n = "half" if n.startswith("half") else n
        val = float(n) if re.fullmatch(r"\d+(\.\d+)?", n) else NUM_WORDS.get(n, 1)
        label = f"{n} {unit}{'' if val == 1 else 's'}" + (" ago" if ago else "")
        return {"text": label.strip(), "days": round(val * UNIT_DAYS[unit], 3)}
    s = SINCE_RE.search(clause_text)
    return {"text": s.group(1), "days": None} if s else None

def extract(text, selected=None):
    """Returns {symptoms, negated, pending, duplicates, notes}. `selected` = names picked from the checklist (supported only)."""
    if not isinstance(text, str): text = ""
    text = text.strip()[:MAX_TEXT]
    norm = normalize(text)
    raw_mentions = []
    for toks, raw in _clauses(norm):
        clause_text = " ".join(raw)
        found, used = _find_mentions(toks)
        found += _semantic(toks, used)
        found += _ambiguous(toks, used)
        dur = _duration(clause_text)
        for m in sorted(found, key=lambda x: x["start"]):
            m["negated"] = _negated(toks, m); m["uncertain"] = (not m["negated"]) and _uncertain(toks, m)
            m["severity"] = _severity(toks, m); m["duration"] = dur
            raw_mentions.append(m)
    # global duration fallback when exactly one distinct duration is mentioned
    durs = {d["text"] for d in (m["duration"] for m in raw_mentions) if d}
    if not durs:
        g = _duration(norm)
        if g:
            for m in raw_mentions: m["duration"] = g
    symptoms, negated, pending, notes = {}, {}, [], []
    dup = {}
    for m in raw_mentions:
        if m["method"] == "ambiguous":
            if m["negated"]: continue
            pid = "ambiguous:" + m["matched"]
            if not any(p["id"] == pid for p in pending):
                pending.append(dict(id=pid, kind="ambiguous", text=m["matched"], severity=m["severity"], duration=m["duration"],
                    question=f"“{m['matched']}” could mean several symptoms. Which did you mean?",
                    options=[{"value": o, "label": o} for o in m["options"]] + [{"value": "__none__", "label": "None of these"}]))
            continue
        name = m["name"]
        if m["negated"]:
            negated.setdefault(name, dict(name=name, supported=m["supported"], matched=m["matched"])); continue
        key = name
        if key in symptoms:
            dup[key] = dup.get(key, 1) + 1
            s = symptoms[key]; s["severity"] = s["severity"] or m["severity"]; s["duration"] = s["duration"] or m["duration"]
            s["uncertain"] = s["uncertain"] and m["uncertain"]; s["confidence"] = max(s["confidence"], m["confidence"])
            continue
        symptoms[key] = dict(name=name, supported=m["supported"], method=m["method"], confidence=m["confidence"], matched_text=m["matched"],
                             severity=m["severity"], duration=m["duration"], uncertain=m["uncertain"], source="text")
    for name in (selected or []):
        if name in SYMPTOMS:
            if name in symptoms: dup[name] = dup.get(name, 1) + 1; symptoms[name]["uncertain"] = False
            else: symptoms[name] = dict(name=name, supported=True, method="selected", confidence=1.0, matched_text=name, severity=None, duration=None, uncertain=False, source="checklist")
            negated.pop(name, None)
    final = []
    for name, s in symptoms.items():
        if name in negated:   # said both "no fever" and "fever" -> conflict
            pending.append(dict(id="conflict:" + name, kind="conflict", text=name, question=f"You mentioned {name.lower()} both as present and as absent. Do you have it?",
                                options=[{"value": "yes", "label": "Yes, I have it"}, {"value": "no", "label": "No, I don't"}], symptom=s)); negated.pop(name, None); continue
        if s["uncertain"]:
            pending.append(dict(id="uncertain:" + name, kind="uncertain", text=s["matched_text"], question=f"You sounded unsure about {name.lower()}. Do you have it?",
                                options=[{"value": "yes", "label": "Yes, include it"}, {"value": "no", "label": "No, leave it out"}], symptom=s)); continue
        if s["method"] in ("fuzzy", "semantic") and s["confidence"] < 0.9:
            pending.append(dict(id="match:" + name, kind="match", text=s["matched_text"], question=f"Did “{s['matched_text']}” mean {name.lower()}?",
                                options=[{"value": "yes", "label": f"Yes, {name}"}, {"value": "no", "label": "No"}], symptom=s)); continue
        final.append(s)
    for k, c in dup.items(): notes.append(f"{k} was mentioned {c} times and counted once.")
    return dict(text=text, symptoms=final, negated=list(negated.values()), pending=pending, duplicates=[dict(name=k, count=c) for k, c in dup.items()], notes=notes)

def resolve(extraction, confirmations):
    """Apply user confirmations. Returns (accepted_symptoms, still_pending)."""
    confirmations = confirmations if isinstance(confirmations, dict) else {}
    accepted = {s["name"]: s for s in extraction["symptoms"]}; still = []
    for p in extraction["pending"]:
        ans = confirmations.get(p["id"])
        valid = {o["value"] for o in p["options"]}
        if ans not in valid: still.append(p); continue
        if p["kind"] == "ambiguous":
            if ans != "__none__":
                accepted.setdefault(ans, dict(name=ans, supported=is_supported(ans), method="confirmed", confidence=1.0, matched_text=p["text"],
                                              severity=p.get("severity"), duration=p.get("duration"), uncertain=False, source="text"))
        elif ans == "yes":
            s = dict(p["symptom"]); s["method"] = "confirmed"; s["uncertain"] = False; accepted[s["name"]] = s
    return list(accepted.values()), still
