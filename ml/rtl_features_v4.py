#!/usr/bin/env python3
"""RTL-level (pre-synthesis) features: what the design contains BEFORE mapping to Sky130 cells.
Usage: python3 ml/rtl_features_v4.py dataset_engine/benchmarks_v4.csv dataset_engine/rtl_features_v4.csv
Runs a light Yosys elaboration (proc/opt/memory, no techmap, no liberty) and counts word-level
operators by kind, plus their total bit width. Takes seconds per design."""
import csv, os, re, subprocess, sys

YOSYS = os.environ.get("YOSYS", "yosys")
KINDS = {
    "arith": {"add", "sub", "neg", "alu", "macc", "lcu"},
    "mul":   {"mul", "div", "mod", "divfloor", "modfloor", "pow"},
    "cmp":   {"eq", "ne", "lt", "le", "gt", "ge", "eqx", "nex"},
    "mux":   {"mux", "pmux", "bmux", "demux", "bwmux"},
    "shift": {"shl", "shr", "sshl", "sshr", "shift", "shiftx"},
    "logic": {"and", "or", "xor", "xnor", "not", "logic_not", "logic_and", "logic_or",
              "reduce_and", "reduce_or", "reduce_xor", "reduce_xnor", "reduce_bool", "pos"},
    "reg":   {"dff", "dffe", "adff", "adffe", "sdff", "sdffe", "sdffce", "aldff", "aldffe",
              "dffsr", "dffsre", "dlatch", "adlatch", "dlatchsr", "ff"},
    "mem":   {"mem", "mem_v2", "memrd", "memrd_v2", "memwr", "memwr_v2"},
}
CELL = re.compile(r"\$([a-z_]+?(?:_v2)?)((?:_\d+)*)$")


def rtl_features(files, top, inc=""):
    incf = f"-I{inc}" if inc else ""
    script = (f"read_verilog {incf} {' '.join(files)}; hierarchy -check -top {top}; proc; flatten; "
              f"opt -fast; memory -nomap; opt -fast; stat -width")
    r = subprocess.run([YOSYS, "-p", script], capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError("yosys failed")
    out = r.stdout.split("Printing statistics")[-1]
    f = {f"rtl_{k}_{m}": 0 for k in KINDS for m in ("n", "bits")}
    f["rtl_wire_bits"] = 0
    m = re.search(r"(\d+)\s+wire bits|wire bits:?\s+(\d+)", out)
    if m:
        f["rtl_wire_bits"] = int(m.group(1) or m.group(2))
    for line in out.splitlines():
        toks = line.split()
        name = next((t for t in toks if t.startswith("$")), None)
        num = next((t for t in toks if t.isdigit()), None)
        if not name or not num:
            continue
        mm = CELL.match(name)
        if not mm:
            continue
        kind_name, widths = mm.group(1), [int(w) for w in mm.group(2).split("_") if w]
        width = widths[0] if widths else 1
        for k, names in KINDS.items():
            if kind_name in names:
                f[f"rtl_{k}_n"] += int(num)
                f[f"rtl_{k}_bits"] += int(num) * width
                break
    f["rtl_ops_n"] = sum(f[f"rtl_{k}_n"] for k in KINDS if k not in ("reg", "mem"))
    return f


if __name__ == "__main__":
    man, out = sys.argv[1:3]
    rows = list(csv.DictReader(open(man)))
    with open(out, "w", newline="") as fh:
        w = None
        for r in rows:
            files = r["files"].split()
            if any("*" in x for x in files):
                import glob; files = sorted(sum((glob.glob(x) for x in files), []))
            try:
                ft = rtl_features(files, r["top"], r.get("inc_dir", ""))
            except Exception as e:
                print(f"FAIL {r['name']}: {e}"); continue
            ft = {"design": r["name"], **ft}
            if w is None:
                w = csv.DictWriter(fh, fieldnames=list(ft)); w.writeheader()
            w.writerow(ft)
            print(f"done: {r['name']}  ops={ft['rtl_ops_n']}  regs_bits={ft['rtl_reg_bits']}")
    print("written:", out)
