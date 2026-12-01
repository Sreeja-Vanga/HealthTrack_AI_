"""Single source of truth for the supported symptom features and their FIXED ORDER.
The order here is used for dataset columns, training and inference.
All data is synthetic and for software demonstration only."""
SYMPTOMS = ["Fever", "Cough", "Headache", "Fatigue", "Sore throat", "Runny nose",
            "Sneezing", "Nausea", "Vomiting", "Diarrhea", "Body aches", "Chills",
            "Shortness of breath", "Chest pain", "Light sensitivity", "Abdominal pain",
            "Rash", "Itchy eyes", "Loss of taste", "Dizziness"]

# Synthetic generating profiles: condition -> {symptom: strength 1-3}
PROFILES = {
    "Flu": {"Fever": 3, "Cough": 2, "Fatigue": 2, "Body aches": 3, "Chills": 2, "Headache": 1},
    "Common cold": {"Cough": 2, "Runny nose": 3, "Sneezing": 3, "Sore throat": 2, "Fatigue": 1},
    "Viral infection": {"Fever": 2, "Fatigue": 2, "Headache": 2, "Body aches": 1, "Chills": 1, "Nausea": 1},
    "Migraine": {"Headache": 3, "Light sensitivity": 3, "Nausea": 2, "Dizziness": 1, "Fatigue": 1},
    "Allergic rhinitis": {"Sneezing": 3, "Runny nose": 2, "Itchy eyes": 3, "Cough": 1},
    "Gastroenteritis": {"Nausea": 3, "Vomiting": 3, "Diarrhea": 3, "Abdominal pain": 2, "Fever": 1},
    "COVID-19-like illness": {"Fever": 2, "Cough": 2, "Fatigue": 2, "Loss of taste": 3, "Shortness of breath": 2, "Sore throat": 1},
    "Bronchitis": {"Cough": 3, "Shortness of breath": 2, "Fatigue": 1, "Chest pain": 1, "Fever": 1},
    "Strep throat": {"Sore throat": 3, "Fever": 2, "Headache": 1, "Body aches": 1, "Rash": 1},
    "Anxiety-related symptoms": {"Dizziness": 2, "Chest pain": 2, "Shortness of breath": 2, "Fatigue": 1, "Nausea": 1},
}
