#!/usr/bin/env python3
"""PreSTA v4 predictor: will this RTL meet setup timing at my clock?

Usage:
  python3 ml/predict_user_design.py <file.v> [more.v ...] --clock 5.0
         [--top NAME] [--clk-port NAME] [--delay 0.3] [--corner tt|ss|ff] [--no-plot]
  python3 ml/predict_user_design.py <file.v> --sdc constraints.sdc     (clock + I/O delays from SDC)
  extra: --all-corners (ss/tt/ff table)   --paths N (worst N paths with fix hints, 0 = off)

Steps: input checks -> Yosys synthesis -> netlist features -> range check
       -> ML prediction (LogReg, RF, XGBoost; saved v4 models, no retraining)
       -> STA sweep in the chosen corner -> safe clock + STA check of the ML answer.
Import run(...) from Streamlit to get the same result as a dict."""
import argparse, json, os, re, subprocess, sys, tempfile
import joblib, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from features_v4 import features as netlist_features

CORNERS = {"ss": ("ss_100C_1v60", 100, 1.60), "tt": ("tt_025C_1v80", 25, 1.80), "ff": ("ff_n40C_1v95", -40, 1.95)}
CLOCK_NAMES = ["clk", "clock", "ck", "clk_i", "clk_in", "wb_clk_i", "sys_clk", "aclk", "hclk", "pclk"]
SV_WORDS = re.compile(r"\b(always_ff|always_comb|always_latch|logic|interface|typedef|package|import)\b")
BORDER = 0.15      # user clock within 15% of the safe clock -> borderline
SWEEP = [round(0.25 * i, 2) for i in range(2, 81)] + [25.0, 30.0, 40.0, 50.0]


SDC_OK = {"create_clock", "set_input_delay", "set_output_delay"}


OUT_PINS = {"Y", "X", "Q", "Q_N", "COUT", "SUM", "HI", "LO"}
PATH_LINE = re.compile(r"^\s*(-?[\d.]+)\s+(-?[\d.]+)\s+[\^v]\s+(\S+?)/(\w+)\s+\((sky130_fd_sc_hd__\w+)\)")
_MODELS = {}


def violation_cutoff():
    """Cut-off for VIOLATED, tuned on training data by ml/tune_threshold_v4.py (default 0.5)."""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "threshold_v4.json")
    return json.load(open(f))["threshold"] if os.path.exists(f) else 0.5


class PrestaError(Exception):
    """A problem with the user's input, shown as a clear message instead of a crash."""


def lib_dir():
    sh = open(os.path.join(ROOT, "dataset_engine/run_experiments.sh")).read()
    return os.path.dirname(re.search(r'^LIB="([^"]+)"', sh, re.M).group(1))


def parse_sdc(path):
    """Read clock period/port and I/O delays from a simple SDC file.
    Used: create_clock, set_input_delay, set_output_delay. Other commands are reported as ignored."""
    if not os.path.isfile(path):
        raise PrestaError(f"SDC file not found: {path}")
    text = re.sub(r"#.*", "", open(path, errors="ignore").read()).replace("\\\n", " ")
    out, ignored = {}, []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        cmd = line.split()[0]
        if cmd == "create_clock":
            m = re.search(r"-period\s+([\d.]+)", line)
            if not m:
                raise PrestaError("create_clock in SDC has no -period.")
            out.setdefault("clock", float(m.group(1)))
            pm = re.search(r"get_ports\s+\{?\s*(\w+)", line)
            if pm:
                out.setdefault("clk_port", pm.group(1))
        elif cmd in ("set_input_delay", "set_output_delay"):
            vals = re.findall(r"(?<![-\w])([\d]+\.?[\d]*)(?![\w])", re.sub(r"\[.*?\]", "", line))
            if vals:
                out.setdefault("in_delay" if cmd == "set_input_delay" else "out_delay", float(vals[0]))
        else:
            ignored.append(cmd)
    if "clock" not in out:
        raise PrestaError("SDC has no create_clock -period.")
    out["ignored"] = sorted(set(ignored))
    return out


def strip_comments(t):
    return re.sub(r"//.*?$|/\*.*?\*/", "", t, flags=re.S | re.M)


def check_inputs(files, top, clk_port):
    """Find top module and clock port, and reject what the flow cannot handle."""
    if not files:
        raise PrestaError("Give at least one Verilog file.")
    src = ""
    for f in files:
        if not os.path.isfile(f):
            raise PrestaError(f"File not found: {f}")
        if not f.endswith((".v", ".vh")):
            raise PrestaError(f"{f}: only Verilog (.v) is supported.")
        src += strip_comments(open(f, errors="ignore").read()) + "\n"
    if not src.strip():
        raise PrestaError("The Verilog file is empty.")
    if SV_WORDS.search(src):
        raise PrestaError("SystemVerilog keywords found (logic/always_ff/...). Only Verilog-2001 is supported.")
    mods = re.findall(r"^\s*module\s+(\w+)", src, re.M)
    if not mods:
        raise PrestaError("No 'module' found in the file(s).")
    if top is None:
        used = {m for m in mods if re.search(rf"^\s*{m}\s+(#\s*\(.*?\)\s*)?\w+\s*\(", src, re.M | re.S)}
        tops = [m for m in mods if m not in used]
        if len(tops) != 1:
            raise PrestaError(f"Could not pick the top module automatically ({', '.join(tops or mods)}). Use --top NAME.")
        top = tops[0]
    elif top not in mods:
        raise PrestaError(f"Top module '{top}' not found. Modules in file: {', '.join(mods)}")
    m = re.search(rf"^\s*module\s+{top}\b(.*?)endmodule", src, re.S | re.M)
    body = m.group(1) if m else src
    inputs = set(re.findall(r"\binput\b[^;)]*?(\w+)\s*(?=[,;)])", body))
    for decl in re.findall(r"\binput\b([^;]*)", body):
        inputs |= set(re.findall(r"\b([A-Za-z_]\w*)\b", re.sub(r"\[.*?\]", "", decl)))
    inputs -= {"input", "wire", "reg", "signed"}
    if clk_port is None:
        found = [c for c in CLOCK_NAMES if any(i.lower() == c for i in inputs)]
        clocky = [i for i in inputs if re.search(r"(^|_)(clk|clock)(_|$)", i.lower())]
        if found:
            clk_port = next(i for i in inputs if i.lower() == found[0])
        elif clocky:
            clk_port = sorted(clocky)[0]
        if len(set(clocky) | ({clk_port} if clk_port else set())) > 1:
            print(f"  note: several clock-like inputs {sorted(set(clocky))}; using '{clk_port}'. "
                  "Multi-clock designs are not supported, results are for this clock only.")
    elif clk_port not in inputs:
        raise PrestaError(f"Clock port '{clk_port}' is not an input of '{top}'.")
    return top, clk_port  # clk_port None -> combinational (virtual clock)


def synthesize(files, top, workdir):
    lib = os.path.join(lib_dir(), "sky130_fd_sc_hd__tt_025C_1v80.lib")
    nl, log = os.path.join(workdir, f"{top}_netlist.v"), os.path.join(workdir, f"{top}_synth.log")
    inc = " ".join(f"-I{d}" for d in sorted({os.path.dirname(os.path.abspath(f)) for f in files}))
    script = (f"read_verilog {inc} {' '.join(files)}; hierarchy -check -top {top}; flatten; proc; opt; "
              f"memory; opt; techmap; opt; dfflibmap -liberty {lib}; abc -liberty {lib}; "
              f"stat -liberty {lib}; write_verilog -noattr {nl}")
    r = subprocess.run(["yosys", "-p", script], capture_output=True, text=True, timeout=1800)
    open(log, "w").write(r.stdout + r.stderr)
    if r.returncode != 0 or not os.path.exists(nl):
        err = [l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l]
        raise PrestaError("Yosys synthesis failed: " + (err[0] if err else f"see {log}"))
    cells = re.findall(r"Number of cells:\s+(\d+)", r.stdout)
    area = re.findall(r"Chip area for module.*?:\s+([\d.]+)", r.stdout)
    if not cells or int(cells[-1]) == 0:
        raise PrestaError("Synthesis produced no cells (design optimised away or has no outputs).")
    return nl, int(cells[-1]), float(area[-1]) if area else 0.0


def sta_sweep(nl, top, clk_port, delay, corner, periods, out_delay=None):
    out_delay = delay if out_delay is None else out_delay
    lib = os.path.join(lib_dir(), f"sky130_fd_sc_hd__{CORNERS[corner][0]}.lib")
    cc = "create_clock -name clk -period $P" + (f" [get_ports {clk_port}]" if clk_port else "")
    tcl = (f"read_liberty {lib}\nread_verilog {nl}\nlink_design {top}\n"
           f"foreach P {{{' '.join(map(str, periods))}}} {{\n  {cc}\n"
           f"  set_input_delay {delay} -clock clk [all_inputs]\n"
           f"  set_output_delay {out_delay} -clock clk [all_outputs]\n"
           f"  puts \"ROW $P\"\n  report_worst_slack -max\n}}\nexit\n")
    with tempfile.NamedTemporaryFile("w", suffix=".tcl", delete=False) as f:
        f.write(tcl)
    r = subprocess.run(["sta", f.name], capture_output=True, text=True, timeout=1800, stdin=subprocess.DEVNULL)
    res, p = {}, None
    for line in r.stdout.splitlines():
        if line.startswith("ROW "):
            p = float(line.split()[1])
        elif line.startswith("worst slack") and p is not None:
            try: res[p] = float(line.split()[-1])
            except ValueError: pass
    if not res:
        raise PrestaError("OpenSTA gave no slack (check the clock port name).")
    return res


def ml_predict(row):
    """P(violation) from the three saved v4 models (loaded once)."""
    preds = {}
    for name in ["LogReg", "RF", "XGBoost"]:
        if name not in _MODELS:
            _MODELS[name] = joblib.load(os.path.join(HERE, "models_v4", f"{name}.pkl"))
        pk = _MODELS[name]
        preds[name] = float(pk["model"].predict_proba(pd.DataFrame([row])[pk["features"]])[0][1])
    return preds


def parse_paths(text):
    """Parse OpenSTA 'report_checks' (full format) into a list of path dicts."""
    paths = []
    for block in text.split("Startpoint:")[1:]:
        lines = block.splitlines()
        start = lines[0].strip()
        end = next((l.split(":", 1)[1].strip() for l in lines if l.startswith("Endpoint:")), "?")
        stages, in_ext, arrival, required, slack, status = [], 0.0, None, None, None, None
        for l in lines:
            if arrival is None:
                m = PATH_LINE.match(l)
                if m and m.group(4) in OUT_PINS and not m.group(5)[17:].startswith(("df", "edf", "sdf")):
                    stages.append((m.group(5).replace("sky130_fd_sc_hd__", ""), float(m.group(1)), m.group(3)))
                if "input external delay" in l:
                    in_ext = float(l.split()[0])
            if "data arrival time" in l and arrival is None:
                arrival = float(l.split()[0])
            if "data required time" in l and required is None:
                required = float(l.split()[0])
            m = re.match(r"^\s*(-?[\d.]+)\s+slack \((MET|VIOLATED)\)", l)
            if m:
                slack, status = float(m.group(1)), m.group(2)
                break
        if arrival is None or slack is None:
            continue
        worst = max(stages, key=lambda c: c[1]) if stages else None
        paths.append(dict(start=start, end=end, stages=len(stages), arrival_ns=arrival, required_ns=required,
                          slack_ns=slack, status=status, input_delay_ns=in_ext,
                          slowest_cell=f"{worst[0]} ({worst[2]}) {worst[1]:.3f} ns" if worst else "-",
                          cells=" > ".join(c[0] for c in stages)))
    return paths


def path_hints(p, logic_depth):
    """Simple, rule-based fix suggestions for one path."""
    h = []
    if p["status"] == "VIOLATED":
        h.append(f"Needs {-p['slack_ns']:.3f} ns: make the path faster or relax the clock.")
    if p["stages"] >= 8:
        h.append(f"Long logic chain ({p['stages']} cells): add a pipeline register in the middle "
                 "or restructure the logic (e.g. split the adder/multiplier).")
    if p["status"] == "VIOLATED" and "input port" in p["start"] and p["arrival_ns"] > 0 and p["input_delay_ns"] / p["arrival_ns"] > 0.3:
        h.append("Starts at an input port and the input delay is a big part of it: register the input, "
                 "or check set_input_delay.")
    if p["status"] == "VIOLATED" and "output port" in p["end"]:
        h.append("Ends at an output port: register the output, or check set_output_delay.")
    if p["stages"] and p["arrival_ns"] > 0 and p["slowest_cell"] != "-":
        d = float(p["slowest_cell"].split()[-2])
        if p["status"] == "VIOLATED" and d / p["arrival_ns"] > 0.3:
            h.append(f"One slow cell takes {100*d/p['arrival_ns']:.0f}% of the path ({p['slowest_cell']}): "
                     "high fan-out or weak drive, consider buffering or a stronger cell.")
    if not h:
        h.append("Path is fine at this clock.")
    return h


def critical_paths(nl, top, clk_port, delay, out_delay, corner, clock, n=3):
    lib = os.path.join(lib_dir(), f"sky130_fd_sc_hd__{CORNERS[corner][0]}.lib")
    cc = f"create_clock -name clk -period {clock}" + (f" [get_ports {clk_port}]" if clk_port else "")
    tcl = (f"read_liberty {lib}\nread_verilog {nl}\nlink_design {top}\n{cc}\n"
           f"set_input_delay {delay} -clock clk [all_inputs]\nset_output_delay {out_delay} -clock clk [all_outputs]\n"
           f"if {{[catch {{report_checks -path_delay max -group_path_count {4 * n} -sort_by_slack -digits 3}}]}} {{\n"
           f"  if {{[catch {{report_checks -path_delay max -group_count {4 * n} -sort_by_slack -digits 3}}]}} {{\n"
           f"    report_checks -path_delay max -digits 3\n  }}\n}}\nexit\n")
    with tempfile.NamedTemporaryFile("w", suffix=".tcl", delete=False) as f:
        f.write(tcl)
    r = subprocess.run(["sta", f.name], capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    setup = [p for p in parse_paths(r.stdout)
             if "recovery" not in p["end"] and "removal" not in p["end"]]   # keep data (setup) paths only
    return sorted(setup, key=lambda p: p["slack_ns"])[:n]


def run(files, clock=None, top=None, clk_port=None, delay=None, corner="tt", plot=True,
        sdc=None, out_delay=None, all_corners=False, paths=3):
    sdc_info = None
    if sdc:
        sdc_info = parse_sdc(sdc)
        clock = sdc_info["clock"] if clock is None else clock
        clk_port = clk_port or sdc_info.get("clk_port")
        delay = sdc_info.get("in_delay", delay)
        out_delay = sdc_info.get("out_delay", out_delay)
    if clock is None:
        raise PrestaError("Give --clock or an SDC file with create_clock.")
    if corner not in CORNERS:
        raise PrestaError("Corner must be ss, tt or ff.")
    if clock <= 0:
        raise PrestaError("Clock period must be positive (ns).")
    delay = round(min(0.5, max(0.1, clock * 0.1)), 2) if delay is None else delay
    out_delay = delay if out_delay is None else out_delay
    top, clk_port = check_inputs(files, top, clk_port)
    work = os.path.join(ROOT, "reports", "user"); os.makedirs(work, exist_ok=True)
    nl, cells, area = synthesize(files, top, work)
    ft = netlist_features(nl)
    _, temp, volt = CORNERS[corner]
    row = dict(clock_period_ns=clock, input_delay=delay, output_delay=out_delay, cell_count=cells,
               chip_area=area, ff_count=ft["ff_count"], comb_count=ft["comb_count"],
               ff_ratio=ft["ff_ratio"], is_seq=int(ft["ff_count"] > 0),
               logic_depth=ft["logic_depth"], max_fanout=ft["max_fanout"],
               avg_fanout=ft["avg_fanout"], temp_c=temp, voltage=volt)

    rng = json.load(open(os.path.join(HERE, "train_range_v4.json")))
    out_of_range = [f"{k} = {row[k]:g} (training range {lo:g} to {hi:g})"
                    for k, (lo, hi) in rng.items() if not lo <= row[k] <= hi]

    preds = ml_predict(row)
    p_viol = (preds["RF"] + preds["XGBoost"]) / 2           # the two best models
    T = violation_cutoff()
    ml_label = "VIOLATED" if p_viol >= T else "PASS"
    # 0% = on the cut-off, 100% = probability 0 or 1
    confidence = round(100 * ((p_viol - T) / (1 - T) if p_viol >= T else (T - p_viol) / T), 1)
    agree = (preds["RF"] >= T) == (preds["XGBoost"] >= T)

    power_mw = None
    pp = os.path.join(HERE, "models_v4", "power_XGBoost.pkl")
    if os.path.exists(pp):
        pk = joblib.load(pp)
        prow = dict(row, freq_ghz=1.0 / clock)
        pv = 10 ** float(pk["model"].predict(pd.DataFrame([prow])[pk["features"]])[0])
        power_mw = round(pv * cells if pk.get("target") == "log10(mW/cell)" else pv, 4)

    sweep = sta_sweep(nl, top, clk_port, delay, corner, sorted(set(SWEEP + [clock])), out_delay)
    safe = next((p for p in sorted(sweep) if sweep[p] >= 0), None)
    sta_slack = sweep.get(clock)
    sta_label = None if sta_slack is None else ("VIOLATED" if sta_slack < 0 else "PASS")
    borderline = safe is not None and abs(clock - safe) <= BORDER * safe

    warnings = []
    if out_of_range:
        warnings.append("Design is outside the training range, trust the STA result, not the ML guess: "
                        + "; ".join(out_of_range))
    if not agree:
        warnings.append("RF and XGBoost disagree, low confidence.")
    if borderline:
        warnings.append(f"Clock {clock} ns is within {int(BORDER*100)}% of the safe clock {safe} ns (borderline).")
    if confidence < 40:
        warnings.append("Low ML confidence.")
    if sdc_info and sdc_info["ignored"]:
        warnings.append("SDC commands not used by PreSTA (only clock and I/O delays are): "
                        + ", ".join(sdc_info["ignored"]))

    result = dict(top=top, clock_port=clk_port or "none (virtual clock)",
                  design_type="sequential" if ft["ff_count"] > 0 else "combinational",
                  corner=corner, clock_ns=clock, io_delay_ns=delay, out_delay_ns=out_delay,
                  constraints="SDC file" if sdc_info else "command line / defaults",
                  power_mw_ml=power_mw, cells=cells, area_um2=round(area, 2),
                  ff_count=ft["ff_count"], comb_count=ft["comb_count"], logic_depth=ft["logic_depth"],
                  max_fanout=ft["max_fanout"], ml_prediction=ml_label,
                  violation_probability={k: round(v, 3) for k, v in preds.items()},
                  confidence_pct=confidence, in_training_range=not out_of_range,
                  sta_slack_ns=sta_slack, sta_result=sta_label,
                  ml_matches_sta=(sta_label == ml_label) if sta_label else None,
                  safe_clock_ns=safe, warnings=warnings, netlist=nl)
    if paths:
        try:
            cp = critical_paths(nl, top, clk_port, delay, out_delay, corner, clock, paths)
            for p in cp:
                p["hints"] = path_hints(p, ft["logic_depth"])
            result["critical_paths"] = cp
        except subprocess.TimeoutExpired:
            result["critical_paths"] = []
    if all_corners:
        table = []
        for c, (_, t, v) in CORNERS.items():
            sw = sweep if c == corner else sta_sweep(nl, top, clk_port, delay, c, sorted(set(SWEEP + [clock])), out_delay)
            s_c = next((p for p in sorted(sw) if sw[p] >= 0), None)
            pr = ml_predict(dict(row, temp_c=t, voltage=v))
            pv_c = (pr["RF"] + pr["XGBoost"]) / 2
            table.append(dict(corner=c, temp_c=t, voltage=v, ml_prediction="VIOLATED" if pv_c >= violation_cutoff() else "PASS",
                              p_violation=round(pv_c, 3),
                              sta_slack_ns=None if sw.get(clock) is None else round(sw[clock], 3),
                              sta_result=None if sw.get(clock) is None else ("VIOLATED" if sw[clock] < 0 else "PASS"),
                              safe_clock_ns=s_c, fmax_mhz=round(1000 / s_c, 1) if s_c else None))
        result["corners"] = table
        worst = max((r["safe_clock_ns"] or 1e9) for r in table)
        result["signoff_clock_ns"] = worst if worst < 1e9 else None
    if plot:
        result["plot"] = save_plot(top, corner, sweep, clock, safe)
    return result


def save_plot(top, corner, sweep, clock, safe):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ps = sorted(p for p in sweep if p <= max(20.0, (safe or 0) * 1.5))
    ws = [sweep[p] for p in ps]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(ps, ws, marker="o", ms=3, color="#1F3A5F")
    ax.axhline(0, color="black", lw=1, ls="--")
    ax.fill_between(ps, ws, 0, where=[w < 0 for w in ws], color="#C0392B", alpha=0.25, label="VIOLATED")
    ax.fill_between(ps, ws, 0, where=[w >= 0 for w in ws], color="#2E8B57", alpha=0.25, label="PASS")
    ax.axvline(clock, color="#6B7280", ls=":", label=f"your clock {clock} ns")
    if safe:
        ax.axvline(safe, color="#2E8B57", ls="-.", label=f"safe clock {safe} ns")
    ax.set_xlabel("Clock period (ns)"); ax.set_ylabel("Worst slack (ns)")
    ax.set_title(f"{top}: STA sweep, {corner} corner"); ax.legend(); ax.grid(alpha=0.3)
    os.makedirs(os.path.join(HERE, "plots"), exist_ok=True)
    path = os.path.join(HERE, "plots", f"live_{top}_{corner}_sweep.png")
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser(description="PreSTA: early setup-timing check for Verilog RTL")
    ap.add_argument("files", nargs="+"); ap.add_argument("--clock", type=float)
    ap.add_argument("--sdc", help="SDC file (create_clock, set_input_delay, set_output_delay)")
    ap.add_argument("--top"); ap.add_argument("--clk-port"); ap.add_argument("--delay", type=float)
    ap.add_argument("--corner", default="tt", choices=list(CORNERS)); ap.add_argument("--no-plot", action="store_true")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    ap.add_argument("--all-corners", action="store_true", help="safe clock / Fmax in ss, tt and ff")
    ap.add_argument("--paths", type=int, default=3, help="worst paths to report with fix hints (0 = off)")
    a = ap.parse_args()
    try:
        r = run(a.files, a.clock, a.top, a.clk_port, a.delay, a.corner, plot=not a.no_plot, sdc=a.sdc,
                all_corners=a.all_corners, paths=a.paths)
    except PrestaError as e:
        print(f"ERROR: {e}"); sys.exit(1)
    except subprocess.TimeoutExpired:
        print("ERROR: tool timed out (design too large?)"); sys.exit(1)
    if a.json:
        print(json.dumps(r, indent=1)); return
    line = "=" * 52
    print(f"\n{line}\n  PreSTA result: {r['top']}  ({r['design_type']}, {r['corner']} corner)\n{line}")
    print(f"  Clock / I/O delay : {r['clock_ns']} ns / in {r['io_delay_ns']} out {r['out_delay_ns']} ns"
          f"   (clock port: {r['clock_port']}, from {r['constraints']})")
    print(f"  Cells / area      : {r['cells']} / {r['area_um2']} um2")
    print(f"  FF / comb / depth : {r['ff_count']} / {r['comb_count']} / {r['logic_depth']}   max fan-out {r['max_fanout']}")
    print(f"  Training range    : {'inside' if r['in_training_range'] else 'OUTSIDE'}")
    print("-" * 52)
    vp = r["violation_probability"]
    print(f"  ML prediction     : {r['ml_prediction']}   (confidence {r['confidence_pct']}%)")
    print(f"    P(violation)    : LogReg {vp['LogReg']:.2f} | RF {vp['RF']:.2f} | XGBoost {vp['XGBoost']:.2f}")
    print(f"  STA check         : {r['sta_result']}  (worst slack {r['sta_slack_ns']} ns)"
          + ("" if r["ml_matches_sta"] is None else ("   ML correct" if r["ml_matches_sta"] else "   ML WRONG")))
    print(f"  Safe clock (STA)  : {r['safe_clock_ns'] if r['safe_clock_ns'] else 'none up to 50 ns'} ns")
    if r["power_mw_ml"] is not None:
        print(f"  Power (ML est.)   : {r['power_mw_ml']} mW  (vectorless, input activity 0.1)")
    for w in r["warnings"]:
        print(f"  ! {w}")
    if r.get("corners"):
        print("-" * 52 + "\n  All corners (same clock and I/O delay):")
        print(f"    {'corner':6s} {'ML':9s} {'STA':9s} {'slack':>7s} {'safe clk':>9s} {'Fmax':>9s}")
        for c in r["corners"]:
            fm = f"{c['fmax_mhz']} MHz" if c["fmax_mhz"] else "-"
            print(f"    {c['corner']:6s} {c['ml_prediction']:9s} {str(c['sta_result']):9s} "
                  f"{str(c['sta_slack_ns']):>7s} {str(c['safe_clock_ns']) + ' ns':>9s} {fm:>9s}")
        if r.get("signoff_clock_ns"):
            print(f"  Sign-off clock (worst corner): {r['signoff_clock_ns']} ns "
                  f"({round(1000 / r['signoff_clock_ns'], 1)} MHz)")
    for i, p in enumerate(r.get("critical_paths", []), 1):
        print("-" * 52 + f"\n  Path {i}: slack {p['slack_ns']} ns ({p['status']}), {p['stages']} cells, "
              f"arrival {p['arrival_ns']} ns")
        print(f"    from {p['start']}\n    to   {p['end']}")
        print(f"    slowest cell: {p['slowest_cell']}")
        for h in p["hints"]:
            print(f"    > {h}")
    if r.get("plot"):
        print(f"  Plot              : {r['plot']}")
    print(line)


if __name__ == "__main__":
    main()
