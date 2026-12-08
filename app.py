"""PreSTA Streamlit app (v4). Run: streamlit run app.py
Upload Verilog (+ optional SDC), pick clock / corner, get ML prediction + STA check + safe clock."""
import os, sys, tempfile
import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ml"))
import predict_user_design as presta

st.set_page_config(page_title="PreSTA", layout="wide")
st.title("PreSTA: early setup-timing check")
st.caption("Verilog RTL → Yosys (Sky130) → netlist features → ML (LogReg, RF, XGBoost) → "
           "OpenSTA check and safe clock. Trained on 139 designs, 3 corners, 20,016 STA runs.")

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.header("Inputs")
    files = st.file_uploader("Verilog file(s)", type=["v", "vh"], accept_multiple_files=True)
    sdc = st.file_uploader("SDC constraints (optional)", type=["sdc"])
    if sdc:
        st.caption("Clock period, clock port and I/O delays are read from the SDC.")
        clock, auto_delay = None, True
    else:
        clock = st.number_input("Clock period (ns)", min_value=0.1, max_value=50.0, value=5.0, step=0.25)
        auto_delay = st.checkbox("Auto I/O delay (10% of clock, 0.1 to 0.5 ns)", value=True)
    delay = None if auto_delay else st.number_input("I/O delay (ns)", 0.0, 5.0, 0.3, 0.05)
    corner = st.selectbox("Corner", ["tt", "ss", "ff"],
                          format_func=lambda c: {"tt": "tt (typical, 25°C, 1.80 V)",
                                                 "ss": "ss (slow, 100°C, 1.60 V)",
                                                 "ff": "ff (fast, -40°C, 1.95 V)"}[c])
    all_corners = st.checkbox("Check all corners (ss / tt / ff)", value=True)
    n_paths = st.slider("Worst paths to explain", 0, 5, 3)
    with st.expander("Advanced (leave empty for auto-detect)"):
        top = st.text_input("Top module") or None
        clk_port = st.text_input("Clock port") or None
    names = [f.name for f in files] if files else []
    if len(names) != len(set(names)):
        st.error("The same file is uploaded twice. Remove one.")
    go = st.button("Run PreSTA", type="primary", disabled=not files or len(names) != len(set(names)))

st.info("Works best for single-clock Verilog-2001 designs from about 7 to 10,000 cells. "
        "Outside the training range the tool says so, and the STA result should be trusted.")

if go:
    work = tempfile.mkdtemp(prefix="presta_")
    paths = []
    for f in files:
        p = os.path.join(work, f.name)
        open(p, "wb").write(f.getbuffer()); paths.append(p)
    sdc_path = None
    if sdc:
        sdc_path = os.path.join(work, sdc.name)
        open(sdc_path, "wb").write(sdc.getbuffer())
    with st.spinner("Synthesis, prediction and STA sweep..."):
        try:
            r = presta.run(paths, clock, top=top, clk_port=clk_port, delay=delay, corner=corner, sdc=sdc_path,
                           all_corners=all_corners, paths=n_paths)
        except presta.PrestaError as e:
            st.error(f"Input problem: {e}"); st.stop()
        except Exception as e:
            st.error(f"Tool error: {e}"); st.stop()
    st.session_state.history.append(r)

    st.subheader(f"{r['top']}  ·  {r['design_type']}  ·  {r['corner']} corner")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("ML prediction", r["ml_prediction"], f"confidence {r['confidence_pct']}%", delta_color="off")
    c2.metric("STA check", r["sta_result"] or "n/a",
              None if r["sta_slack_ns"] is None else f"slack {r['sta_slack_ns']} ns", delta_color="off")
    c3.metric("Safe clock (STA)", f"{r['safe_clock_ns']} ns" if r["safe_clock_ns"] else "> 50 ns")
    c4.metric("Power (ML estimate)", f"{r['power_mw_ml']} mW" if r.get("power_mw_ml") is not None else "n/a")
    c5.metric("Training range", "inside" if r["in_training_range"] else "OUTSIDE")
    if r["ml_matches_sta"] is False:
        st.error("ML guess differs from STA. Use the STA result.")
    for w in r["warnings"]:
        st.warning(w)

    left, right = st.columns([1, 1.4])
    with left:
        st.markdown("**Design details**")
        st.table(pd.DataFrame({
            "value": [r["design_type"], r["clock_port"], r["constraints"], r["clock_ns"], r["io_delay_ns"],
                      r["out_delay_ns"], r["cells"], r["area_um2"], r["ff_count"], r["comb_count"],
                      r["logic_depth"], r["max_fanout"]]},
            index=["design type", "clock port", "constraints from", "clock (ns)", "input delay (ns)",
                   "output delay (ns)", "cells", "area (um²)", "flip-flops", "comb cells",
                   "logic depth", "max fan-out"]).astype(str))
        st.markdown("**P(violation) per model**")
        st.bar_chart(pd.Series(r["violation_probability"], name="P(violation)"))
    with right:
        if r.get("plot"):
            st.image(r["plot"], caption="STA sweep: worst slack vs clock period")

    if r.get("corners"):
        st.markdown("**All corners** (same clock and I/O delay)")
        st.dataframe(pd.DataFrame(r["corners"]))
        if r.get("signoff_clock_ns"):
            st.success(f"Sign-off clock (worst corner): {r['signoff_clock_ns']} ns "
                       f"= {round(1000 / r['signoff_clock_ns'], 1)} MHz")
    if r.get("critical_paths"):
        st.markdown("**Worst paths and what to fix**")
        for i, p in enumerate(r["critical_paths"], 1):
            with st.expander(f"Path {i}: slack {p['slack_ns']} ns ({p['status']}), {p['stages']} logic cells",
                             expanded=(i == 1)):
                st.write(f"From **{p['start']}** to **{p['end']}**")
                st.write(f"Arrival {p['arrival_ns']} ns, required {p['required_ns']} ns, "
                         f"slowest cell {p['slowest_cell']}")
                st.code(p["cells"] or "-", language=None)
                for h in p["hints"]:
                    st.markdown(f"- {h}")

if st.session_state.history:
    st.divider()
    st.markdown("**Designs checked in this session**")
    h = pd.DataFrame(st.session_state.history)[
        ["top", "design_type", "corner", "clock_ns", "cells", "logic_depth", "ml_prediction",
         "confidence_pct", "sta_result", "ml_matches_sta", "safe_clock_ns", "power_mw_ml", "in_training_range"]]
    st.dataframe(h)
    st.download_button("Download table (CSV)", h.to_csv(index=False), "presta_results.csv")
