import re, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

df = pd.read_csv("archive/old_data/timing_dataset_v2.csv")
feat = {}
for d in df["design"].unique():
    t = open(f"reports/{d}_netlist.v").read()
    cells = re.findall(r"^\s*sky130_fd_sc_hd__(\w+)\s+\S+\s*\(", t, re.M)
    ff = sum(c.startswith(("df", "edf", "sdf")) for c in cells)
    comb = len(cells) - ff
    ratio = ff / max(len(cells), 1)
    feat[d] = (ff, comb, ratio, "sequential" if ff > 0 else "combinational")
df["ff_count"] = df["design"].map(lambda d: feat[d][0])
df["comb_count"] = df["design"].map(lambda d: feat[d][1])
df["ff_ratio"] = df["design"].map(lambda d: feat[d][2])
df["category"] = df["design"].map(lambda d: feat[d][3])
df.to_csv("dataset_engine/timing_dataset_v3.csv", index=False)
print(df.groupby("category")["design"].nunique())

y = df["setup_violated"]; g = df["design"]
sets = {
 "baseline: period only": ["clock_period_ns"],
 "period+delays": ["clock_period_ns","input_delay","output_delay"],
 "old 5 features": ["clock_period_ns","input_delay","output_delay","cell_count","chip_area"],
 "5 + ff/comb/ratio": ["clock_period_ns","input_delay","output_delay","cell_count","chip_area","ff_count","comb_count","ff_ratio"],
}
for sname, cols in sets.items():
    for mname, m in [("LogReg", LogisticRegression(max_iter=3000)),
                     ("RF", RandomForestClassifier(n_estimators=100, random_state=42))]:
        a = []; f = []
        for tr, te in GroupKFold(n_splits=5).split(df, y, g):
            m.fit(df.iloc[tr][cols], y.iloc[tr]); p = m.predict(df.iloc[te][cols])
            a.append(accuracy_score(y.iloc[te], p)); f.append(f1_score(y.iloc[te], p, zero_division=0))
        print(f"{sname:24s} {mname:7s} acc {sum(a)/5:.3f}  f1 {sum(f)/5:.3f}")
