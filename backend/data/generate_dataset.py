"""Generate the MOCK (synthetic) symptom dataset. Not clinical data."""
import csv, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model.schema import SYMPTOMS, PROFILES

def generate(rows_per_class=150, seed=42):
    rng = random.Random(seed)
    rows = []
    for condition, profile in PROFILES.items():
        for _ in range(rows_per_class):
            while True:
                row = {}
                for s in SYMPTOMS:
                    p = min(0.95, 0.30 + 0.20 * profile[s]) if s in profile else 0.06
                    row[s] = int(rng.random() < p)
                if any(row.values()):
                    break
            row["condition"] = condition
            rows.append(row)
    rng.shuffle(rows)
    return rows

if __name__ == "__main__":
    out = Path(__file__).with_name("symptoms_dataset.csv")
    rows = generate()
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SYMPTOMS + ["condition"])
        w.writeheader(); w.writerows(rows)
    print(f"Wrote {len(rows)} synthetic rows to {out}")
