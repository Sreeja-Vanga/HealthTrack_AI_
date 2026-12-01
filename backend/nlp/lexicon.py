"""Symptom lexicon: canonical name -> phrases. `supported` canonical names MUST equal model.schema.SYMPTOMS.
Unsupported symptoms are routed to RAG only and are never passed to XGBoost."""
from model.schema import SYMPTOMS

SUPPORTED_PHRASES = {
    "Fever": ["fever", "feverish", "high temperature", "raised temperature", "temperature", "running a temperature", "pyrexia", "febrile"],
    "Cough": ["cough", "coughing", "dry cough", "wet cough", "hacking cough"],
    "Headache": ["headache", "headaches", "head ache", "head pain", "head hurts", "pain in my head", "sore head"],
    "Fatigue": ["fatigue", "tired", "tiredness", "exhausted", "exhaustion", "no energy", "lethargic", "lethargy", "worn out", "drained", "weary"],
    "Sore throat": ["sore throat", "throat pain", "painful throat", "scratchy throat", "throat hurts", "throat ache", "pharyngitis"],
    "Runny nose": ["runny nose", "running nose", "nasal discharge", "dripping nose", "stuffy nose", "blocked nose", "nasal congestion", "congestion", "snotty nose", "rhinorrhea"],
    "Sneezing": ["sneezing", "sneeze", "sneezes", "sneezy"],
    "Nausea": ["nausea", "nauseous", "nauseated", "queasy", "feel sick", "feeling sick", "sick to my stomach", "sick to stomach"],
    "Vomiting": ["vomiting", "vomit", "vomited", "throwing up", "threw up", "throw up", "puking", "puke", "being sick"],
    "Diarrhea": ["diarrhea", "diarrhoea", "loose stools", "loose stool", "watery stools", "runny stools", "loose motions"],
    "Body aches": ["body aches", "body ache", "body pain", "aching body", "muscle aches", "muscle ache", "muscle pain", "myalgia", "achy", "aching muscles", "sore muscles", "aches and pains"],
    "Chills": ["chills", "chill", "shivering", "shivers", "shaking with cold", "rigors"],
    "Shortness of breath": ["shortness of breath", "short of breath", "breathless", "breathlessness", "difficulty breathing", "trouble breathing", "hard to breathe", "cant breathe", "can not breathe", "cannot breathe", "out of breath", "dyspnea", "dyspnoea", "struggling to breathe", "wheezing", "breathing difficulty"],
    "Chest pain": ["chest pain", "chest pains", "pain in my chest", "chest discomfort", "chest tightness", "tight chest", "chest hurts", "pressure in my chest", "chest ache"],
    "Light sensitivity": ["light sensitivity", "sensitive to light", "sensitivity to light", "photophobia", "lights hurt", "bright light hurts", "light bothers"],
    "Abdominal pain": ["abdominal pain", "stomach pain", "stomach ache", "stomachache", "belly pain", "tummy ache", "tummy pain", "stomach cramps", "abdominal cramps", "pain in my stomach", "belly ache", "stomach hurts", "tummy hurts", "cramps in my stomach"],
    "Rash": ["rash", "skin rash", "rashes", "red spots", "hives", "skin eruption", "red patches"],
    "Itchy eyes": ["itchy eyes", "itchy eye", "eyes itch", "eyes are itchy", "itching eyes", "eye itching", "itchiness in eyes"],
    "Loss of taste": ["loss of taste", "lost my taste", "cant taste", "can not taste", "cannot taste", "no sense of taste", "taste loss", "lost taste", "ageusia", "loss of smell and taste", "lost my sense of taste"],
    "Dizziness": ["dizziness", "dizzy", "lightheaded", "light headed", "lightheadedness", "vertigo", "room spinning", "feel faint", "feeling faint", "spinning", "giddy"],
}

# Symptoms the XGBoost model does NOT support -> RAG only.
UNSUPPORTED_PHRASES = {
    "Back pain": ["back pain", "backache", "back ache", "lower back pain", "pain in my back", "sore back", "back hurts"],
    "Joint pain": ["joint pain", "joint pains", "achy joints", "painful joints", "sore joints", "arthralgia", "knee pain", "joints hurt"],
    "Sleep problems": ["insomnia", "cant sleep", "can not sleep", "trouble sleeping", "difficulty sleeping", "sleeping problems", "sleep problems", "not sleeping well", "waking up at night"],
    "Heart palpitations": ["palpitations", "heart palpitations", "racing heart", "heart racing", "fluttering heart", "heart pounding", "irregular heartbeat", "skipped heartbeat"],
    "Constipation": ["constipation", "constipated", "hard stools", "cant poop", "difficulty passing stool"],
    "Heartburn": ["heartburn", "acid reflux", "acid indigestion", "burning in my chest after eating", "reflux", "indigestion"],
    "Bloating": ["bloating", "bloated", "swollen belly", "gas pain", "gassy"],
    "Earache": ["earache", "ear ache", "ear pain", "pain in my ear", "ear hurts"],
    "Toothache": ["toothache", "tooth ache", "tooth pain", "pain in my tooth", "dental pain"],
    "Blurred vision": ["blurred vision", "blurry vision", "vision problems", "cant see clearly", "double vision"],
    "Swelling": ["swelling", "swollen ankles", "swollen legs", "swollen feet", "swollen glands", "swollen lymph nodes", "puffy ankles"],
    "Frequent urination": ["frequent urination", "peeing a lot", "urinating frequently", "urinating a lot", "need to pee often"],
    "Painful urination": ["painful urination", "burning when i pee", "burning urination", "pain when peeing", "burning when urinating", "pain when urinating"],
    "Weight loss": ["weight loss", "losing weight", "lost weight", "unexplained weight loss"],
    "Loss of appetite": ["loss of appetite", "no appetite", "not hungry", "lost my appetite", "poor appetite", "decreased appetite"],
    "Muscle cramps": ["muscle cramps", "leg cramps", "cramping", "muscle spasms"],
    "Numbness or tingling": ["numbness", "tingling", "pins and needles", "numb hands", "numb feet", "tingling in my hands", "tingling in my feet"],
    "Anxiety": ["anxiety", "anxious", "panic attacks", "panic attack", "feeling worried all the time"],
    "Low mood": ["depression", "depressed", "low mood", "feeling down", "feeling hopeless", "sadness"],
    "Sweating": ["night sweats", "excessive sweating", "sweating a lot", "sweating at night"],
    "Dry mouth": ["dry mouth", "excessive thirst", "very thirsty", "increased thirst"],
    "Hair loss": ["hair loss", "losing hair", "hair falling out", "thinning hair"],
    "Dry skin": ["dry skin", "itchy skin", "itching", "itchy", "skin itching"],
    "Eye pain": ["eye pain", "pain in my eye", "red eyes", "eye redness", "painful eyes"],
    "Hoarseness": ["hoarse voice", "hoarseness", "lost my voice", "losing my voice"],
    "Neck pain": ["neck pain", "stiff neck", "sore neck", "neck stiffness"],
    "Weakness": ["muscle weakness", "weak legs", "weak arms", "weakness in my arm", "weakness in my leg"],
    "Memory problems": ["memory loss", "forgetful", "memory problems", "trouble concentrating", "brain fog", "poor concentration"],
    "Menstrual problems": ["heavy periods", "irregular periods", "painful periods", "period pain", "missed period"],
    "Mouth ulcers": ["mouth ulcer", "mouth ulcers", "canker sore"],
}

# Vague phrases that can mean several symptoms: ask the user to confirm.
AMBIGUOUS = {
    "pain": ["Headache", "Chest pain", "Abdominal pain", "Back pain", "Joint pain", "Body aches"],
    "ache": ["Headache", "Body aches", "Abdominal pain", "Joint pain"],
    "aches": ["Body aches", "Joint pain", "Headache"],
    "sick": ["Nausea", "Vomiting", "Fatigue", "Fever"],
    "unwell": ["Fatigue", "Fever", "Nausea", "Body aches"],
    "feeling hot": ["Fever", "Sweating"],
    "feeling cold": ["Chills", "Fever"],
    "hot": ["Fever"],
    "weak": ["Fatigue", "Weakness"],
    "stomach problems": ["Abdominal pain", "Nausea", "Diarrhea", "Constipation"],
    "stomach upset": ["Abdominal pain", "Nausea", "Diarrhea", "Vomiting"],
    "upset stomach": ["Abdominal pain", "Nausea", "Diarrhea", "Vomiting"],
    "flu like": ["Fever", "Body aches", "Chills", "Cough", "Fatigue"],
    "flu-like": ["Fever", "Body aches", "Chills", "Cough", "Fatigue"],
    "tight": ["Chest pain", "Shortness of breath"],
    "spinning": ["Dizziness"],
    "blocked": ["Runny nose"],
    "cold": ["Runny nose", "Chills", "Sneezing"],
    "bad throat": ["Sore throat"],
    "nauseated and weak": ["Nausea", "Fatigue"],
    "running": ["Runny nose", "Diarrhea"],
    "burning": ["Heartburn", "Painful urination", "Abdominal pain"],
    "faint": ["Dizziness"],
    "not feeling well": ["Fatigue", "Fever", "Nausea", "Body aches"],
    "off colour": ["Fatigue", "Fever"],
}

def all_supported():
    assert list(SUPPORTED_PHRASES) == SYMPTOMS, "lexicon must mirror model feature order"
    return SYMPTOMS
