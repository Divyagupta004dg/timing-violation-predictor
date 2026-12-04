#!/usr/bin/env python3
"""Structural features from a Yosys Sky130 netlist.
Usage: python3 ml/features_v4.py <manifest.csv> <netlist_dir> <out.csv>
logic_depth = most combinational cells on any path (flip-flops break the path).
Fan-out counts only nets driven by a cell (clock and primary inputs excluded)."""
import re, sys, csv
from collections import defaultdict
OUT_PINS = {"Y", "X", "Q", "Q_N", "COUT", "SUM", "HI", "LO"}
FF_PREFIX = ("df", "edf", "sdf")
CELL_RE = re.compile(r"^\s*sky130_fd_sc_hd__(\w+)\s+(\S+)\s*\((.*?)\);", re.S | re.M)
PIN_RE = re.compile(r"\.(\w+)\(\s*(.*?)\s*\)\s*(?:,|$)", re.S)
ASSIGN_RE = re.compile(r"^\s*assign\s+(.+?)\s*=\s*(.+?)\s*;", re.M)

def norm(n): return n.strip()
def features(path):
    t = open(path).read()
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x]); x = parent[x]
        return x
    for a, b in ASSIGN_RE.findall(t):
        a, b = norm(a), norm(b)
        if "{" in a or "{" in b or "'" in b: continue
        parent[find(a)] = find(b)
    cells = []
    for typ, inst, body in CELL_RE.findall(t):
        ins, outs = [], []
        for pin, net in PIN_RE.findall(body):
            net = norm(net)
            if not net or "'" in net: continue
            (outs if pin in OUT_PINS else ins).append(find(net))
        cells.append((typ, ins, outs))
    ff = sum(c[0].startswith(FF_PREFIX) for c in cells)
    comb = len(cells) - ff
    driver, fan = {}, defaultdict(int)
    for i, (typ, ins, outs) in enumerate(cells):
        for o in outs: driver[o] = i
        for n in ins: fan[n] += 1
    memo, onstack = {}, set()
    sys.setrecursionlimit(1000000)
    def depth(net):
        if net in memo: return memo[net]
        i = driver.get(net)
        if i is None or cells[i][0].startswith(FF_PREFIX) or net in onstack:
            return 0
        onstack.add(net)
        d = 1 + max((depth(n) for n in cells[i][1]), default=0)
        onstack.discard(net); memo[net] = d
        return d
    ld = max((depth(n) for n in driver), default=0)
    fo = [fan[n] for n in driver if fan[n] > 0]
    return dict(ff_count=ff, comb_count=comb, ff_ratio=round(ff / max(len(cells), 1), 4),
                design_type="sequential" if ff > 0 else "combinational",
                logic_depth=ld, max_fanout=max(fo, default=0),
                avg_fanout=round(sum(fo) / max(len(fo), 1), 3))

if __name__ == "__main__":
    man, ndir, out = sys.argv[1:4]
    rows = list(csv.DictReader(open(man)))
    with open(out, "w", newline="") as f:
        w = None
        for r in rows:
            try:
                ft = features(f"{ndir}/{r['name']}_netlist.v")
            except FileNotFoundError:
                print("missing netlist:", r["name"]); continue
            ft = {"design": r["name"], **ft}
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(ft)); w.writeheader()
            w.writerow(ft)
    print("written:", out)
