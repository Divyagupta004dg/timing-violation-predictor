import subprocess
import sys
import os
import re
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

LIB = "/home/divya/OpenLane/designs/full_adder/runs/RUN_2026.01.16_13.45.09/issue_reproducible/pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"

# -- Train on the real-benchmark dataset (pre-STA features only) --------
# WNS/TNS are NOT used as inputs: they are outputs of the STA step.
df = pd.read_csv('dataset_engine/timing_dataset_v3.csv')
features = ['clock_period_ns', 'input_delay', 'output_delay',
            'cell_count', 'chip_area', 'ff_count', 'comb_count', 'ff_ratio']
X = df[features]
y = df['setup_violated']

rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(X, y)
xgb = XGBClassifier(n_estimators=100, random_state=42, eval_metric='logloss')
xgb.fit(X, y)
print(f"Models ready (trained on {df['design'].nunique()} designs, {len(df)} samples).\n")

# -- Inputs ------------------------------------------------------------
if len(sys.argv) < 4:
    print("Usage: python3 predict_user_design.py <file.v> <top_module> <clock_ns> [input_delay] [output_delay]")
    print("Example: python3 predict_user_design.py my_design.v my_alu 8.0 0.5 0.5")
    sys.exit(1)

verilog_file = sys.argv[1]
top_module   = sys.argv[2]
clock_period = float(sys.argv[3])
input_delay  = float(sys.argv[4]) if len(sys.argv) > 4 else round(clock_period * 0.1, 2)
output_delay = float(sys.argv[5]) if len(sys.argv) > 5 else input_delay

if not os.path.exists(verilog_file):
    print(f"ERROR: File not found: {verilog_file}")
    sys.exit(1)

print(f"Design file  : {verilog_file}")
print(f"Top module   : {top_module}")
print(f"Clock period : {clock_period} ns")
print(f"Input delay  : {input_delay} ns")
print("-" * 45)

# -- Step 1: Synthesis (same recipe as the dataset engine) ------------
print("\n[1/4] Running Yosys synthesis...")
os.makedirs("reports", exist_ok=True)
netlist_file = f"reports/user_{top_module}_netlist.v"
synth_log    = f"reports/user_{top_module}_synth.log"

synth_cmd = f"""
read_verilog {verilog_file}
hierarchy -check -top {top_module}
flatten
proc; opt; techmap; opt
dfflibmap -liberty {LIB}
abc -liberty {LIB}
stat -liberty {LIB}
write_verilog -noattr {netlist_file}
"""

result = subprocess.run(['yosys', '-p', synth_cmd], capture_output=True, text=True)
with open(synth_log, 'w') as f:
    f.write(result.stdout + result.stderr)

cells = 0
area = 0.0
for line in result.stdout.splitlines():
    if 'Number of cells:' in line:
        cells = int(line.strip().split()[-1])
    if 'Chip area for module' in line:
        area = float(line.strip().split()[-1])

if cells == 0:
    print("ERROR: Synthesis failed. Check your Verilog file.")
    sys.exit(1)

# structural features from the netlist (same rule as training)
net = open(netlist_file).read()
cell_names = re.findall(r"^\s*sky130_fd_sc_hd__(\w+)\s+\S+\s*\(", net, re.M)
ff_count = sum(c.startswith(("df", "edf", "sdf")) for c in cell_names)
comb_count = len(cell_names) - ff_count
ff_ratio = ff_count / max(len(cell_names), 1)
category = "sequential" if ff_count > 0 else "combinational"

print(f"    Cells : {cells}")
print(f"    Area  : {area:.2f} um2")
print(f"    Flip-flops: {ff_count}  Comb cells: {comb_count}  ({category})")

# -- Clock port detection ---------------------------------------------
m = re.search(r"module\s+%s\s*\(([^;]*)\)\s*;" % re.escape(top_module), net, re.S)
ports = re.findall(r"[A-Za-z_][A-Za-z0-9_$]*", m.group(1)) if m else []
clock_port = None
for cand in ("clk", "CLK", "clock", "CK", "ck", "Clk"):
    if cand in ports:
        clock_port = cand
        break

if clock_port:
    CLK_CMD = f"create_clock -name clk -period {{P}} [get_ports {clock_port}]"
    print(f"    Clock port: {clock_port}")
else:
    CLK_CMD = "create_clock -name clk -period {P}"
    print("    Clock port: none found (using a virtual clock)")


def run_sta(period, extra=""):
    tcl = f"""
read_liberty {LIB}
read_verilog {netlist_file}
link_design {top_module}
{CLK_CMD.format(P=period)}
set_input_delay {input_delay} -clock clk [all_inputs]
set_output_delay {output_delay} -clock clk [all_outputs]
report_wns
report_tns
{extra}
exit
"""
    path = f"/tmp/user_sta_{top_module}.tcl"
    with open(path, 'w') as f:
        f.write(tcl)
    r = subprocess.run(['sta', path], capture_output=True, text=True)
    wns, tns = 0.0, 0.0
    for line in r.stdout.splitlines():
        if line.startswith('wns'):
            try: wns = float(line.split()[2])
            except: pass
        if line.startswith('tns'):
            try: tns = float(line.split()[2])
            except: pass
    return wns, tns


# -- Step 2: STA (ground truth for the tested clock) ------------------
print("\n[2/4] Running OpenSTA timing analysis...")
wns, tns = run_sta(clock_period)
print(f"    WNS : {wns} ns")
print(f"    TNS : {tns} ns")

# -- Step 3: ML prediction (uses NO wns/tns) --------------------------
print("\n[3/4] Running ML prediction...")
sample = pd.DataFrame([[clock_period, input_delay, output_delay,
                        cells, area, ff_count, comb_count, ff_ratio]],
                      columns=features)

rf_pred  = rf.predict(sample)[0]
xgb_pred = xgb.predict(sample)[0]
rf_prob  = rf.predict_proba(sample)[0][1]
xgb_prob = xgb.predict_proba(sample)[0][1]

print(f"    Random Forest  : {'VIOLATED' if rf_pred else 'PASS'} (violation prob: {rf_prob*100:.1f}%)")
print(f"    XGBoost        : {'VIOLATED' if xgb_pred else 'PASS'} (violation prob: {xgb_prob*100:.1f}%)")

# -- Range check against training data --------------------------------
out_of_range = []
for col, val in (("cell_count", cells), ("ff_ratio", ff_ratio)):
    lo, hi = df[col].min(), df[col].max()
    if val < lo or val > hi:
        out_of_range.append(f"{col}={val:.3g} (training range {lo:.3g} to {hi:.3g})")
if out_of_range:
    print("    OUT OF RANGE: " + "; ".join(out_of_range))
    print("    Prediction is low-confidence. Trust the STA result.")

# -- Step 4: Safe clock via STA sweep ---------------------------------
print("\n[4/4] Finding minimum safe clock period...")
safe_clock = None
for clk in np.arange(0.5, 20.0, 1.0):
    w, _ = run_sta(clk)
    if w >= 0.0:
        safe_clock = clk
        break

# -- Final result -----------------------------------------------------
print("\n" + "=" * 45)
print("           PREDICTION RESULT")
print("=" * 45)
print(f"  Design        : {top_module}")
print(f"  Tested clock  : {clock_period} ns")
print(f"  STA WNS       : {wns} ns   (ground truth)")
print(f"  STA TNS       : {tns} ns")
print(f"  Cells         : {cells}")
print(f"  Area          : {area:.2f} um2")
print(f"  Category      : {category}")
print("-" * 45)

if rf_pred == 0 and xgb_pred == 0:
    print("  STATUS        : TIMING PASS")
    print(f"  Clock {clock_period}ns looks SAFE for this design.")
else:
    print("  STATUS        : TIMING VIOLATED")
    if safe_clock:
        print(f"  SUGGESTION    : Use clock >= {safe_clock} ns")
        print("  (Minimum safe clock found by STA sweep)")
    else:
        print("  SUGGESTION    : Design too slow for tested range.")

truth = "VIOLATED" if wns < 0 else "PASS"
print(f"  STA check     : {truth}")
print("=" * 45)

# -- Design-specific WNS vs clock plot ---------------------------------
print("\nGenerating design-specific timing plot...")
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sweep_clocks, sweep_wns = [], []
for clk in np.arange(0.5, 15.0, 0.5):
    w, _ = run_sta(clk)
    sweep_clocks.append(clk)
    sweep_wns.append(w)

plt.figure(figsize=(9, 5))
display_vals = [w if w < 0 else 0.3 for w in sweep_wns]
colors = ['red' if w < 0 else 'green' for w in sweep_wns]
plt.bar(sweep_clocks, display_vals, color=colors, width=0.4, alpha=0.8)
plt.axhline(y=0, color='black', linestyle='--', linewidth=1)
plt.xlabel('Clock Period (ns)')
plt.ylabel('WNS (ns), green bars show PASS region')
plt.title(f'Timing Sweep: {top_module}\n(Red = Violation, Green = Pass)')
plt.grid(axis='y', alpha=0.3)
for clk, w in zip(sweep_clocks, sweep_wns):
    label = f'{w:.2f}' if w < 0 else 'PASS'
    y_pos = w if w < 0 else 0.32
    plt.text(clk, y_pos, label, ha='center', fontsize=7, rotation=90)
plt.tight_layout()
plt.savefig(f'ml/live_{top_module}_sweep.png', dpi=150)
print(f"Saved: ml/live_{top_module}_sweep.png")
