#!/usr/bin/env python3
"""PreSTA v4 extra experiments (for the paper):
  A. Predict BEFORE synthesis: RTL-only features vs netlist features (setup violation, design-wise)
  B. Power prediction (regression, design-wise): R2 and mean % error, + saves power model for the tool
  C. Runtime: full STA sweep vs ML prediction
Usage: python3 ml/eval_extra_v4.py     (each part runs only if its input file exists)"""
import os, time, warnings
import numpy as np, pandas as pd, joblib
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, f1_score, recall_score, r2_score
from xgboost import XGBClassifier, XGBRegressor
warnings.filterwarnings("ignore")
D = "dataset_engine"
os.makedirs("ml/models_v4", exist_ok=True)
gkf = GroupKFold(n_splits=5)

BASE = ["clock_period_ns", "input_delay", "output_delay"]
CORNER = ["temp_c", "voltage"]
NETLIST = ["cell_count", "chip_area", "ff_count", "comb_count", "ff_ratio", "is_seq",
           "logic_depth", "max_fanout", "avg_fanout"]


def cv_classify(df, cols, make):
    y, g = df["setup_violated"], df["design"]
    a, f, r = [], [], []
    for tr, te in gkf.split(df, y, g):
        p = make().fit(df.iloc[tr][cols], y.iloc[tr]).predict(df.iloc[te][cols])
        a.append(accuracy_score(y.iloc[te], p)); f.append(f1_score(y.iloc[te], p)); r.append(recall_score(y.iloc[te], p))
    return np.mean(a), np.mean(f), np.mean(r)


CLF = {"RF": lambda: RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1),
       "XGBoost": lambda: XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.1,
                                        random_state=42, n_jobs=-1, eval_metric="logloss")}

# ---------- A. before synthesis ----------
if os.path.exists(f"{D}/rtl_features_v4.csv"):
    print("=== A. Setup-violation prediction: before vs after synthesis (design-wise 5-fold) ===")
    df = pd.read_csv(f"{D}/timing_dataset_v4.csv")
    df["is_seq"] = (df["design_type"] == "sequential").astype(int)
    rtl = pd.read_csv(f"{D}/rtl_features_v4.csv")
    df = df.merge(rtl, on="design", how="inner")
    RTL = [c for c in rtl.columns if c != "design"]
    sets = {"RTL only (before synthesis)": BASE + RTL + CORNER,
            "Netlist (after synthesis)": BASE + NETLIST + CORNER,
            "RTL + netlist": BASE + RTL + NETLIST + CORNER}
    rows = []
    for s, cols in sets.items():
        for m, mk in CLF.items():
            a, f, r = cv_classify(df, cols, mk)
            rows.append(dict(inputs=s, model=m, accuracy=round(a, 3), f1=round(f, 3), recall_violated=round(r, 3)))
            print(f"{s:30s} {m:8s} acc {a:.3f}  f1 {f:.3f}  recall {r:.3f}")
    pd.DataFrame(rows).to_csv("ml/results_rtl_v4.csv", index=False)
    print(f"({df.design.nunique()} designs, {len(df)} rows)  saved ml/results_rtl_v4.csv\n")

# ---------- B. power ----------
if os.path.exists(f"{D}/power_v4.csv"):
    print("=== B. Total power prediction (regression, design-wise 5-fold) ===")
    pw = pd.read_csv(f"{D}/power_v4.csv")
    pw = pw[pw["p_total_w"] > 0]
    ft = pd.read_csv(f"{D}/features_v4.csv")
    ft["is_seq"] = (ft["design_type"] == "sequential").astype(int)
    cells = (pd.read_csv(f"{D}/timing_dataset_v4.csv")
             .groupby("design")[["cell_count", "chip_area"]].first().reset_index())
    pw = pw.merge(ft, on="design").merge(cells, on="design")
    cmap = {"ss": (100, 1.60), "tt": (25, 1.80), "ff": (-40, 1.95)}
    pw["temp_c"] = pw["corner"].map(lambda c: cmap[c][0]); pw["voltage"] = pw["corner"].map(lambda c: cmap[c][1])
    pw["freq_ghz"] = 1.0 / pw["clock_period_ns"]
    pw["p_total_mw"] = pw["p_total_w"] * 1e3
    PCOLS = ["clock_period_ns", "freq_ghz", "cell_count", "chip_area", "ff_count", "comb_count",
             "ff_ratio", "is_seq", "logic_depth", "max_fanout", "avg_fanout", "temp_c", "voltage"]
    # target: power per cell (log). Power grows with size, so this removes most of the 5-decade spread.
    y = np.log10(pw["p_total_mw"] / pw["cell_count"]); g = pw["design"]
    REG = {"RF": lambda: RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1),
           "XGBoost": lambda: XGBRegressor(n_estimators=400, max_depth=6, learning_rate=0.05, random_state=42, n_jobs=-1)}
    rows = []
    for m, mk in REG.items():
        r2s, ape = [], []
        for tr, te in gkf.split(pw, y, g):
            p = mk().fit(pw.iloc[tr][PCOLS], y.iloc[tr]).predict(pw.iloc[te][PCOLS])
            cells = pw.iloc[te]["cell_count"].values
            true, pred = pw.iloc[te]["p_total_mw"].values, (10 ** p) * cells
            r2s.append(r2_score(np.log10(true), np.log10(pred)))
            ape.extend(np.abs(pred - true) / true * 100)
        ape = np.array(ape)
        r = dict(model=m, r2_log_power=round(np.mean(r2s), 3), median_pct_error=round(np.median(ape), 1),
                 within_25pct=round((ape <= 25).mean() * 100, 1), within_2x=round((ape <= 100).mean() * 100, 1))
        rows.append(r)
        print(f"{m:8s} R2(log power) {r['r2_log_power']:.3f}  median error {r['median_pct_error']}%  "
              f"within 25%: {r['within_25pct']}%  within 2x: {r['within_2x']}%")
    pd.DataFrame(rows).to_csv("ml/results_power_v4.csv", index=False)
    joblib.dump({"model": REG["XGBoost"]().fit(pw[PCOLS], y), "features": PCOLS, "target": "log10(mW/cell)"},
                "ml/models_v4/power_XGBoost.pkl")
    print(f"({pw.design.nunique()} designs, {len(pw)} rows, power {pw.p_total_mw.min():.3g} to "
          f"{pw.p_total_mw.max():.3g} mW)  saved ml/results_power_v4.csv, ml/models_v4/power_XGBoost.pkl\n")

# ---------- C. runtime ----------
if os.path.exists(f"{D}/sta_runtime_v4.csv") and os.path.exists("ml/models_v4/XGBoost.pkl"):
    print("=== C. Runtime: STA sweep vs ML ===")
    rt = pd.read_csv(f"{D}/sta_runtime_v4.csv")
    rt = rt[rt["rows"] > 0]
    pk = joblib.load("ml/models_v4/XGBoost.pkl")
    df = pd.read_csv(f"{D}/timing_dataset_v4.csv")
    df["is_seq"] = (df["design_type"] == "sequential").astype(int)
    X = df[pk["features"]].iloc[:48]
    pk["model"].predict(X)
    t0 = time.perf_counter()
    for _ in range(20):
        pk["model"].predict(X)
    ml_s = (time.perf_counter() - t0) / 20
    bins = pd.cut(rt["cells"], [0, 100, 1000, 5000, 1e9], labels=["<100", "100-1k", "1k-5k", ">5k"])
    tab = rt.groupby(bins, observed=True)["total_s"].agg(["count", "mean"]).reset_index()
    tab.columns = ["cells", "design_corners", "sta_48_runs_s"]
    tab["ml_48_predictions_s"] = round(ml_s, 4)
    tab["speedup_x"] = (tab["sta_48_runs_s"] / ml_s).round(0)
    tab["sta_48_runs_s"] = tab["sta_48_runs_s"].round(2)
    print(tab.to_string(index=False))
    print("Note: STA time = one OpenSTA session (library load + 48 runs); synthesis time not included.")
    tab.to_csv("ml/results_runtime_v4.csv", index=False)
    print("saved ml/results_runtime_v4.csv")
