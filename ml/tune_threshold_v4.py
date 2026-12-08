#!/usr/bin/env python3
"""Pick the VIOLATED cut-off from TRAINING data only (no peeking at the test designs).
Out-of-fold P(violation) = mean of RF and XGBoost, design-wise 5-fold.
Chooses the cut-off with the best F2 score (recall counts twice as much as precision,
because a missed violation is worse than a false alarm). Saves ml/threshold_v4.json."""
import json, warnings
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, recall_score, precision_score, fbeta_score
from xgboost import XGBClassifier
warnings.filterwarnings("ignore")

df = pd.read_csv("dataset_engine/timing_dataset_v4.csv")
df["is_seq"] = (df["design_type"] == "sequential").astype(int)
COLS = ["clock_period_ns", "input_delay", "output_delay", "cell_count", "chip_area", "ff_count",
        "comb_count", "ff_ratio", "is_seq", "logic_depth", "max_fanout", "avg_fanout", "temp_c", "voltage"]
y, g = df["setup_violated"].values, df["design"]
oof = np.zeros(len(df))
for tr, te in GroupKFold(n_splits=5).split(df, y, g):
    rf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1).fit(df.iloc[tr][COLS], y[tr])
    xg = XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.1, random_state=42,
                       n_jobs=-1, eval_metric="logloss").fit(df.iloc[tr][COLS], y[tr])
    oof[te] = (rf.predict_proba(df.iloc[te][COLS])[:, 1] + xg.predict_proba(df.iloc[te][COLS])[:, 1]) / 2

rows = []
for t in np.arange(0.20, 0.61, 0.05):
    p = (oof >= t).astype(int)
    rows.append(dict(threshold=round(t, 2), accuracy=round(accuracy_score(y, p), 3),
                     recall=round(recall_score(y, p), 3), precision=round(precision_score(y, p), 3),
                     f2=round(fbeta_score(y, p, beta=2), 3)))
tab = pd.DataFrame(rows)
print(tab.to_string(index=False))
best = tab.loc[tab.f2.idxmax()]
json.dump({"threshold": float(best.threshold), "chosen_by": "max F2 on design-wise out-of-fold predictions"},
          open("ml/threshold_v4.json", "w"), indent=1)
tab.to_csv("ml/results_threshold_v4.csv", index=False)
print(f"\nchosen threshold {best.threshold}: accuracy {best.accuracy}, recall {best.recall} "
      f"(was {tab[tab.threshold == 0.5].recall.values[0]} at 0.5)  saved ml/threshold_v4.json")
