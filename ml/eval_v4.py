#!/usr/bin/env python3
"""PreSTA v4: design-wise evaluation + final model training.
Usage: python3 ml/eval_v4.py
Reads dataset_engine/timing_dataset_v4.csv and writes:
  ml/results_v4.csv        ablation table (accuracy, F1, recall of VIOLATED)
  ml/models_v4/*.pkl       LogReg, RF, XGBoost trained on ALL data (for the tool)
  ml/train_range_v4.json   min/max of every input seen in training (for range warnings)"""
import json, os, warnings
import pandas as pd, joblib
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, recall_score
from xgboost import XGBClassifier
warnings.filterwarnings("ignore")

DATA = "dataset_engine/timing_dataset_v4.csv"
df = pd.read_csv(DATA)
df["is_seq"] = (df["design_type"] == "sequential").astype(int)
y, groups = df["setup_violated"], df["design"]

BASE = ["clock_period_ns", "input_delay", "output_delay"]
SIZE = ["cell_count", "chip_area"]
SHAPE = ["ff_count", "comb_count", "ff_ratio", "is_seq"]
DEPTH = ["logic_depth", "max_fanout", "avg_fanout"]
CORNER = ["temp_c", "voltage"]
SETS = {
    "1 clock only":              ["clock_period_ns"],
    "2 + I/O delays":            BASE,
    "3 + size (cells, area)":    BASE + SIZE,
    "4 + shape (ff, comb, ratio)": BASE + SIZE + SHAPE,
    "5 + depth, fan-out":        BASE + SIZE + SHAPE + DEPTH,
    "6 + corner (temp, V)":      BASE + SIZE + SHAPE + DEPTH + CORNER,
}
MODELS = {
    "LogReg":  lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)),
    "RF":      lambda: RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1),
    "XGBoost": lambda: XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.1,
                                     random_state=42, n_jobs=-1, eval_metric="logloss"),
}

print(f"Data: {len(df)} rows, {df.design.nunique()} designs, "
      f"{(y==1).sum()} VIOLATED / {(y==0).sum()} PASS")
print(df.groupby("source")["design"].nunique().to_string(), "\n")

gkf = GroupKFold(n_splits=5)
out = []
for sname, cols in SETS.items():
    for mname, make in MODELS.items():
        accs, f1s, recs = [], [], []
        for tr, te in gkf.split(df, y, groups):
            m = make().fit(df.iloc[tr][cols], y.iloc[tr])
            p = m.predict(df.iloc[te][cols])
            accs.append(accuracy_score(y.iloc[te], p))
            f1s.append(f1_score(y.iloc[te], p))
            recs.append(recall_score(y.iloc[te], p))
        r = dict(inputs=sname, model=mname, accuracy=round(sum(accs)/5, 3),
                 f1=round(sum(f1s)/5, 3), recall_violated=round(sum(recs)/5, 3))
        out.append(r)
        print(f"{sname:30s} {mname:8s} acc {r['accuracy']:.3f}  f1 {r['f1']:.3f}  recall {r['recall_violated']:.3f}")

os.makedirs("ml/models_v4", exist_ok=True)
pd.DataFrame(out).to_csv("ml/results_v4.csv", index=False)

FINAL = SETS["6 + corner (temp, V)"]
for mname, make in MODELS.items():
    joblib.dump({"model": make().fit(df[FINAL], y), "features": FINAL}, f"ml/models_v4/{mname}.pkl")
rng = {c: [float(df[c].min()), float(df[c].max())] for c in FINAL}
json.dump(rng, open("ml/train_range_v4.json", "w"), indent=1)
print("\nsaved: ml/results_v4.csv, ml/models_v4/{LogReg,RF,XGBoost}.pkl, ml/train_range_v4.json")
