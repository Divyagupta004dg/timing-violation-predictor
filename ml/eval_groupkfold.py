import sys, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
csv = sys.argv[1] if len(sys.argv) > 1 else "dataset_engine/timing_dataset_v2_15designs.csv"
df = pd.read_csv(csv)
X = df[["clock_period_ns","input_delay","output_delay","cell_count","chip_area"]]
y = df["setup_violated"]; g = df["design"]
k = min(5, g.nunique())
for name, m in [("LogReg", LogisticRegression(max_iter=2000)),
                ("RandomForest", RandomForestClassifier(n_estimators=100, random_state=42))]:
    accs, f1s = [], []
    for tr, te in GroupKFold(n_splits=k).split(X, y, g):
        m.fit(X.iloc[tr], y.iloc[tr]); p = m.predict(X.iloc[te])
        accs.append(accuracy_score(y.iloc[te], p)); f1s.append(f1_score(y.iloc[te], p, zero_division=0))
    print(f"{name}: acc {sum(accs)/k:.3f}  f1 {sum(f1s)/k:.3f}  (folds={k}, designs={g.nunique()})")
