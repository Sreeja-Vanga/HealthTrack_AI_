"""Standalone, deliberately conservative emergency screen. Rule-based, independent of the ML model and the RAG system.
It over-warns on purpose. It is NOT a diagnosis and its rules REQUIRE CLINICAL REVIEW before any real-world use."""
import re

DISCLAIMER = ("This automated safety screen is conservative, is not a diagnosis, and its rules require clinical review before any "
              "real-world use. If you think you may be having an emergency, do not wait for this tool: contact your local emergency "
              "number (for example 112, 911, 999) or go to the nearest emergency department.")
NEG = re.compile(r"\b(no|not|never|without|denies|denied|dont|doesnt|didnt|isnt|wasnt|nor|free of|negative for)\b[^.;!?]{0,35}$")
LEVEL = {"none": 0, "urgent": 1, "emergency": 2}

# (id, level, regex, message)
RULES = [
 ("breathing", "emergency", r"\b(cant|cannot|can not|unable to|struggling to|hard to|difficult to|trouble) (breathe|breathing)\b|\bgasping\b|\bblue (lips|face)\b|\bsevere (shortness of breath|breathlessness|difficulty breathing)\b",
  "Severe difficulty breathing can be life-threatening."),
 ("chest", "emergency", r"\bchest (pain|pressure|tightness|discomfort)\b[^.;!?]{0,80}\b(arm|jaw|back|sweat|sweating|faint|fainting|dizzy|nausea|breath|crushing|severe|spreading|radiat\w*)\b|\b(crushing|severe|pressure in my|tight band around my) chest\b|\bpain (spreading|radiating) (to|down)\b[^.;!?]{0,20}\b(arm|jaw)\b",
  "Chest pain with these features can be a sign of a heart attack."),
 ("stroke", "emergency", r"\b(face|facial) (is )?(drooping|droop|dropped)\b|\bslurred speech\b|\bcant (speak|talk) properly\b|\bsudden(ly)? (weakness|numbness|loss of vision|confusion|trouble speaking|difficulty speaking)\b|\bweak(ness)? (on|in) (one|my left|my right) (side|arm|leg)\b",
  "These can be stroke warning signs; time matters."),
 ("thunderclap", "emergency", r"\bworst headache (of|in) my life\b|\bthunderclap\b|\bsudden (severe|terrible|intense) headache\b",
  "A sudden, severe headache needs urgent assessment."),
 ("meningitis", "emergency", r"\bstiff neck\b[^.;!?]{0,60}\b(fever|rash|light|headache)\b|\b(fever|rash|headache)\b[^.;!?]{0,60}\bstiff neck\b|\brash\b[^.;!?]{0,40}\bdoes ?n.?t fade\b",
  "Stiff neck with fever, rash or severe headache needs urgent assessment."),
 ("self_harm", "emergency", r"\b(kill myself|suicid\w*|want to die|end my life|ending my life|hurt myself|self harm|take my own life)\b",
  "If you are thinking about harming yourself, please contact emergency services or a local crisis line right now, or tell someone you trust."),
 ("consciousness", "emergency", r"\b(passed out|blacked out|lost consciousness|unconscious|unresponsive|not responding|seizure|convulsion|fitting|collapsed|confused and|disoriented)\b",
  "Loss of consciousness, seizures or new confusion need emergency care."),
 ("bleeding", "emergency", r"\b(vomiting|vomited|coughing|coughed|spitting) (up )?blood\b|\b(severe|heavy|uncontrolled) bleeding\b|\bblack,? tarry stool\w*\b|\bblood in (my )?(vomit|stool)\b",
  "Significant or unexplained bleeding needs urgent care."),
 ("allergy", "emergency", r"\b(swelling|swollen) (of |in )?(my )?(lips|tongue|throat|face)\b[^.;!?]{0,80}|\bthroat (is )?(closing|swelling)\b|\banaphyla\w*\b",
  "Swelling of the lips, tongue or throat can signal a severe allergic reaction."),
 ("chest_any", "urgent", r"\bchest (pain|pains|pressure|tightness|discomfort)\b", "Chest pain should be assessed promptly by a clinician."),
 ("breath_any", "urgent", r"\b(shortness of breath|short of breath|breathless\w*|wheez\w*|difficulty breathing)\b", "Breathing difficulty should be assessed promptly."),
 ("severe_abdo", "urgent", r"\b(severe|terrible|unbearable|excruciating) (abdominal|stomach|belly|tummy) (pain|ache)\b", "Severe abdominal pain should be assessed promptly."),
 ("dehydration", "urgent", r"\b(cant|cannot) keep (anything|fluids|water|food) down\b|\bno urine\b|\bnot (peeing|urinating)\b", "Possible dehydration should be assessed promptly."),
]

def _temp_flag(text):
    for m in re.finditer(r"\b(\d{2,3}(?:\.\d)?)\s*(?:°|degrees?)?\s*(c|f|celsius|fahrenheit)\b", text):
        v, u = float(m.group(1)), m.group(2)[0]
        if (u == "c" and 39.5 <= v < 45) or (u == "f" and 103 <= v < 115): return True
    return False

def evaluate(text, symptoms=()):
    """text: raw user text (any case). symptoms: accepted symptom dicts (name/severity/duration) from the extractor."""
    t = re.sub(r"[^a-z0-9.,;!?\- ]", " ", (text or "").lower().replace("'", "")); t = re.sub(r"\s+", " ", t)
    hits = {}
    def add(rid, level, msg):
        if rid not in hits: hits[rid] = dict(rule=rid, level=level, message=msg)
    for rid, level, rx, msg in RULES:
        for m in re.finditer(rx, t):
            if NEG.search(t[max(0, m.start() - 45):m.start()]): continue   # "no chest pain", "denies seizures"
            add(rid, level, msg); break
    if _temp_flag(t): add("high_temp", "urgent", "A very high temperature should be assessed promptly.")
    names = {s["name"]: s for s in symptoms}
    c, b = names.get("Chest pain"), names.get("Shortness of breath")
    if c and b: add("chest_breath", "emergency", "Chest pain together with shortness of breath can be a sign of a heart or lung emergency.")
    if c and c.get("severity") == "severe": add("chest_severe", "emergency", "Severe chest pain can be a sign of a heart emergency.")
    if c: add("chest_any", "urgent", "Chest pain should be assessed promptly by a clinician.")
    if b: add("breath_any", "urgent", "Breathing difficulty should be assessed promptly.")
    for s in symptoms:
        if s.get("severity") == "severe" and s["name"] not in ("Chest pain",): add("severe_" + s["name"], "urgent", f"Severe {s['name'].lower()} should be assessed by a clinician.")
        d = (s.get("duration") or {}).get("days")
        if s["name"] == "Fever" and d is not None and d >= 3: add("fever_days", "urgent", "A fever lasting three days or more should be assessed by a clinician.")
        if s["name"] in ("Vomiting", "Diarrhea") and d is not None and d >= 2: add("gi_days", "urgent", "Vomiting or diarrhea for two days or more risks dehydration; seek medical advice.")
    # hits with emergency level supersede their "urgent" cousins
    lvl = max((LEVEL[h["level"]] for h in hits.values()), default=0)
    level = {0: "none", 1: "urgent", 2: "emergency"}[lvl]
    headline = {"emergency": "Possible emergency: seek emergency medical care now.",
                "urgent": "Your symptoms may need prompt medical attention. Please contact a clinician soon.",
                "none": None}[level]
    return dict(level=level, headline=headline, triggers=sorted(hits.values(), key=lambda h: -LEVEL[h["level"]]), disclaimer=DISCLAIMER,
                requires_clinical_review=True, is_diagnosis=False)
