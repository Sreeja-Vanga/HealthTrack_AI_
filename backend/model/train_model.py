"""Train XGBoost (primary) and Random Forest (baseline) on the mock dataset.
Usage:  python model/train_model.py
Outputs (model/artifacts/): model_pipeline.joblib, metrics.json, confusion_matrix.png, feature_importance.png"""
import json, sys
from pathlib import Path
import joblib, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model.schema import SYMPTOMS
SEED = 42

def evaluate(name, model, X_te, y_te, classes):
    pred = model.predict(X_te)
    return {"model": name,
            "accuracy": round(float(accuracy_score(y_te, pred)), 4),
            "macro_f1": round(float(f1_score(y_te, pred, average="macro")), 4),
            "weighted_f1": round(float(f1_score(y_te, pred, average="weighted")), 4),
            "per_class": classification_report(y_te, pred, target_names=classes, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y_te, pred).tolist()}

def train(data_path=None, out_dir=None, charts=True):
    data_path = Path(data_path or ROOT / "data" / "symptoms_dataset.csv")
    out_dir = Path(out_dir or ROOT / "model" / "artifacts"); out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(data_path)
    missing = [c for c in SYMPTOMS + ["condition"] if c not in df.columns]
    if missing: raise ValueError(f"Dataset missing columns: {missing}")
    X = df[SYMPTOMS].astype(int).values            # fixed feature order
    le = LabelEncoder(); y = le.fit_transform(df["condition"])
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED, stratify=y)
    xgb = XGBClassifier(n_estimators=150, max_depth=4, learning_rate=0.1, objective="multi:softprob",
                        eval_metric="mlogloss", random_state=SEED, n_jobs=1)
    xgb.fit(X_tr, y_tr)
    rf = RandomForestClassifier(n_estimators=200, random_state=SEED, n_jobs=1).fit(X_tr, y_tr)
    metrics = {"dataset_rows": int(len(df)), "train_rows": int(len(X_tr)), "test_rows": int(len(X_te)),
               "note": "Synthetic data; results do not reflect clinical performance.",
               "xgboost": evaluate("XGBoost", xgb, X_te, y_te, le.classes_),
               "random_forest": evaluate("Random Forest", rf, X_te, y_te, le.classes_)}
    joblib.dump({"model": xgb, "label_encoder": le, "features": SYMPTOMS, "model_name": "XGBoost"}, out_dir / "model_pipeline.joblib")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    if charts:
        plt.figure(figsize=(9, 7))
        sns.heatmap(np.array(metrics["xgboost"]["confusion_matrix"]), annot=True, fmt="d", cmap="Blues",
                    xticklabels=le.classes_, yticklabels=le.classes_)
        plt.title("XGBoost confusion matrix (synthetic test set)"); plt.xlabel("Predicted"); plt.ylabel("Actual")
        plt.xticks(rotation=45, ha="right"); plt.tight_layout(); plt.savefig(out_dir / "confusion_matrix.png", dpi=120); plt.close()
        imp = pd.Series(xgb.feature_importances_, index=SYMPTOMS).sort_values()
        plt.figure(figsize=(7, 6)); imp.plot.barh(color="#0f766e")
        plt.title("XGBoost feature importance (interpret cautiously)"); plt.tight_layout()
        plt.savefig(out_dir / "feature_importance.png", dpi=120); plt.close()
    return metrics

if __name__ == "__main__":
    m = train()
    for k in ("xgboost", "random_forest"):
        print(f"{m[k]['model']:14s} accuracy={m[k]['accuracy']}  macro-F1={m[k]['macro_f1']}  weighted-F1={m[k]['weighted_f1']}")
