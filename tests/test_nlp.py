import pytest
from nlp.extractor import extract, resolve
from nlp.lexicon import SUPPORTED_PHRASES
from model.schema import SYMPTOMS

def names(r): return {s["name"] for s in r["symptoms"]}

def test_lexicon_matches_model_feature_order():
    assert list(SUPPORTED_PHRASES) == SYMPTOMS and len(SYMPTOMS) == 20

def test_multiple_symptoms_one_sentence_and_synonyms():
    r = extract("I have a runny nose, feel nauseous and my head hurts and I keep throwing up")
    assert {"Runny nose", "Nausea", "Headache", "Vomiting"} <= names(r)

def test_exact_vs_synonym_method():
    r = {s["name"]: s for s in extract("fever and feeling queasy")["symptoms"]}
    assert r["Fever"]["method"] == "exact" and r["Nausea"]["method"] == "synonym"

def test_negation_scope():
    r = extract("I have a cough but no fever or chills, and a headache")
    assert names(r) == {"Cough", "Headache"} and {n["name"] for n in r["negated"]} == {"Fever", "Chills"}
    assert "Fever" not in names(extract("I don't have a fever"))
    assert names(extract("cough, no fever, and a sore throat")) == {"Cough", "Sore throat"}

def test_uncertainty_requires_confirmation():
    r = extract("maybe a fever")
    assert r["symptoms"] == [] and r["pending"][0]["kind"] == "uncertain"
    acc, still = resolve(r, {"uncertain:Fever": "yes"})
    assert [s["name"] for s in acc] == ["Fever"] and not still
    acc, _ = resolve(r, {"uncertain:Fever": "no"}); assert acc == []

def test_ambiguous_asks_user():
    r = extract("I just have pain")
    p = r["pending"][0]; assert p["kind"] == "ambiguous" and any(o["value"] == "Headache" for o in p["options"])
    acc, _ = resolve(r, {p["id"]: "Back pain"}); assert acc[0]["name"] == "Back pain" and not acc[0]["supported"]
    assert resolve(r, {p["id"]: "not-an-option"})[1]            # invalid answers stay pending

def test_typo_matching():
    assert "Diarrhea" in names(extract("bad diarrea since monday"))
    r = extract("headake"); assert r["pending"] and r["pending"][0]["kind"] == "match"

def test_body_part_composition():
    assert "Abdominal pain" in names(extract("my belly really hurts"))

def test_duplicates_counted_once():
    r = extract("fever, high temperature, and a fever again")
    assert [s["name"] for s in r["symptoms"]] == ["Fever"] and r["duplicates"][0]["count"] == 3

def test_conflict_detected():
    r = extract("I have a fever. I don't have a fever."); assert r["pending"][0]["kind"] == "conflict"

@pytest.mark.parametrize("text,sev", [("severe headache", "severe"), ("mild cough", "mild"), ("terrible sore throat", "severe")])
def test_severity(text, sev): assert extract(text)["symptoms"][0]["severity"] == sev

@pytest.mark.parametrize("text,days", [("cough for 3 days", 3), ("fever for two weeks", 14), ("headache for a few days", 3), ("nausea 5 hours", 5 / 24)])
def test_duration(text, days): assert extract(text)["symptoms"][0]["duration"]["days"] == pytest.approx(days, rel=0.01)

def test_duration_since():
    assert extract("cough since yesterday")["symptoms"][0]["duration"]["text"] == "since yesterday"

def test_garbage_and_empty():
    assert extract("")["symptoms"] == [] and extract("asdf qwer zxcv")["symptoms"] == [] and extract(None)["symptoms"] == []

def test_checklist_merge_and_unsupported_flag():
    r = extract("back pain", ["Fever"]); d = {s["name"]: s for s in r["symptoms"]}
    assert d["Fever"]["supported"] and d["Fever"]["source"] == "checklist" and d["Back pain"]["supported"] is False
