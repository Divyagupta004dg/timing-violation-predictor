#!/usr/bin/env python3
"""Is 139 designs enough? Two honesty checks for the timing model (XGBoost, best feature set).
  1. Design-wise 5-fold accuracy split by source (how well each kind of design is predicted)
  2. Hold out whole sources: train WITHOUT a source, test only on it (e.g. never saw OpenCores)
  3. Learning curve: accuracy vs number of training designs
Usage: python3 ml/eval_by_source_v4.py"""
import warnings
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.metrics import accuracy_score, recall_score
from xgboost import XGBClassifier
warnings.filterwarnings("ignore")

df = pd.read_csv("dataset_engine/timing_dataset_v4.csv")
df["is_seq"] = (df["design_type"] == "sequential").astype(int)
COLS = ["clock_period_ns", "input_delay", "output_delay", "cell_count", "chip_area", "ff_count",
        "comb_count", "ff_ratio", "is_seq", "logic_depth", "max_fanout", "avg_fanout", "temp_c", "voltage"]
y, g = df["setup_violated"], df["design"]
mk = lambda: XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.1, random_state=42,
                           n_jobs=-1, eval_metric="logloss")

print("=== 1. Design-wise 5-fold, accuracy by source ===")
pred = np.zeros(len(df), dtype=int)
for tr, te in GroupKFold(n_splits=5).split(df, y, g):
    pred[te] = mk().fit(df.iloc[tr][COLS], y.iloc[tr]).predict(df.iloc[te][COLS])
df["pred"] = pred
rows = []
for s, d in df.groupby("source"):
    rows.append(dict(source=s, designs=d.design.nunique(), rows=len(d),
                     accuracy=round(accuracy_score(d.setup_violated, d.pred), 3),
                     recall_violated=round(recall_score(d.setup_violated, d.pred), 3)))
print(pd.DataFrame(rows).to_string(index=False))

print("\n=== 2. Leave one source out (model never saw this kind of design) ===")
rows = []
for s in sorted(df.source.unique()):
    tr, te = df[df.source != s], df[df.source == s]
    p = mk().fit(tr[COLS], tr.setup_violated).predict(te[COLS])
    rows.append(dict(test_source=s, train_designs=tr.design.nunique(), test_designs=te.design.nunique(),
                     accuracy=round(accuracy_score(te.setup_violated, p), 3),
                     recall_violated=round(recall_score(te.setup_violated, p), 3)))
print(pd.DataFrame(rows).to_string(index=False))

print("\n=== 3. Learning curve (design-wise, 5 random repeats) ===")
designs = df.design.unique()
rng = np.random.default_rng(42)
rows = []
for n in [20, 40, 60, 80, 100, int(len(designs) * 0.8)]:
    accs = []
    for rep in range(5):
        perm = rng.permutation(designs)
        test_d, train_d = perm[: len(designs) // 5], perm[len(designs) // 5:][:n]
        tr, te = df[df.design.isin(train_d)], df[df.design.isin(test_d)]
        accs.append(accuracy_score(te.setup_violated, mk().fit(tr[COLS], tr.setup_violated).predict(te[COLS])))
    rows.append(dict(train_designs=len(train_d), accuracy_mean=round(np.mean(accs), 3), accuracy_std=round(np.std(accs), 3)))
    print(f"train on {len(train_d):3d} designs -> accuracy {np.mean(accs):.3f} ± {np.std(accs):.3f}")
pd.DataFrame(rows).to_csv("ml/results_learning_curve_v4.csv", index=False)
print("saved ml/results_learning_curve_v4.csv")
