# PreSTA: Early Setup-Timing Prediction for RTL

PreSTA tells you, right after synthesis (or even before it), whether a Verilog design will meet
**setup timing** at a chosen clock, in which **corner**, which **paths** fail and why, and what the
**safe clock** is. It uses ML models trained on 20,016 OpenSTA runs, and always shows the real STA
result next to the ML guess, so the final answer is never wrong.

Open tools only: **Yosys**, **OpenSTA**, **Sky130 (sky130_fd_sc_hd)**, Python (scikit-learn, XGBoost), Streamlit.

## Results (all design-wise: test designs are never seen in training)

| Test | Result |
|---|---|
| 5-fold design-wise CV, 139 designs, 3 corners (XGBoost) | **94.9 % accuracy**, recall 95.1 % (98 % with the recall-first cut-off) |
| Real IP the model never saw (all OpenCores held out) | **90.4 %** |
| Before synthesis (RTL-level features only) | **91.7 %** (netlist: 94.9 %) |
| 12 new hand-written designs x 3 clocks | **30/36 correct**, 27/29 when confidence >= 80 % |
| Speed vs. OpenSTA sweep (48 runs) | **370x to 2,400x** faster, gap grows with design size |
| Power estimate (vectorless, activity 0.1) | within 2x for ~90 % of unseen designs (early estimate only) |

Feature ablation (XGBoost accuracy): clock only 0.775, + size 0.816, + shape 0.856,
**+ logic depth / fan-out 0.881**, + corner 0.949.

## What the tool gives you

- PASS / VIOLATED with confidence, from LogReg, Random Forest and XGBoost
- STA check at your clock and the **safe clock** (OpenSTA sweep)
- **All corners** (ss / tt / ff): safe clock, Fmax and a sign-off clock
- **Worst paths with fix hints** (long logic chain, slow cell / high fan-out, I/O-bound paths)
- Training-range check (warns when your design is unlike the training data)
- SDC input (`create_clock`, `set_input_delay`, `set_output_delay`)
- Combinational designs (virtual clock), multi-file designs, auto top and clock detection
- Streamlit app with history table and CSV export

## Quick start

```bash
pip install -r requirements.txt          # also needs yosys and sta (OpenSTA) on PATH
# set the Sky130 .lib path in dataset_engine/run_experiments.sh (LIB=...)

python3 ml/predict_user_design.py test_rtl/fir4.v --clock 5 --all-corners
python3 ml/predict_user_design.py my.v --sdc my.sdc
python3 -m streamlit run app.py
```

Works best for single-clock, synthesizable Verilog-2001 designs from about 7 to 10,000 cells.
SystemVerilog, VHDL, testbenches and multi-clock designs are not supported.

## Dataset

139 designs: 24 ISCAS'89, 9 OpenCores (SPI, I2C, UART, USB PHY, AES, DES...), 71 generated
sequential and 35 generated combinational designs (`dataset_engine/gen_designs.py`).
Each design: Yosys synthesis to Sky130, then OpenSTA at 16 clock periods x 3 I/O delays x 3 corners.

## Rebuild everything

```bash
python3 dataset_engine/gen_designs.py                   # generated RTL + manifest
./dataset_engine/preflight_v4.sh                        # synthesis of all designs
python3 ml/features_v4.py dataset_engine/benchmarks_v4.csv reports/v4 dataset_engine/features_v4.csv
./dataset_engine/run_experiments_v4.sh                  # 20,016 STA runs
./dataset_engine/power_v4.sh                            # power labels
python3 ml/rtl_features_v4.py dataset_engine/benchmarks_v4.csv dataset_engine/rtl_features_v4.csv
python3 ml/eval_v4.py                                   # ablation + saved models
python3 ml/eval_extra_v4.py                             # before-synthesis, power, runtime
python3 ml/eval_by_source_v4.py                         # per-source, leave-source-out, learning curve
python3 ml/tune_threshold_v4.py                         # recall-first cut-off
```

## Repository map

| Path | What it is |
|---|---|
| `dataset_engine/benchmarks_v4.csv` | list of the 139 designs (files, top, clock port) |
| `dataset_engine/gen_designs.py` | generator for the 106 parameterized designs |
| `dataset_engine/preflight_v4.sh`, `run_experiments_v4.sh`, `power_v4.sh` | synthesis, STA and power engines |
| `dataset_engine/timing_dataset_v4.csv` | the dataset (20,016 rows) |
| `ml/features_v4.py`, `ml/rtl_features_v4.py` | netlist and RTL-level features |
| `ml/eval_*.py`, `ml/tune_threshold_v4.py` | experiments; results in `ml/results_*.csv` |
| `ml/predict_user_design.py` | the tool (CLI, also used by the app) |
| `app.py` | Streamlit app |
| `test_rtl/` | 12 unseen test designs |
| `archive/` | earlier versions (the Phase-2 model used WNS/TNS as inputs, i.e. target leakage, and was replaced) |

## Limitations

Pre-layout (no wire parasitics, ideal clock), one PDK, synthesis without a timing target,
small-to-medium designs only, vectorless power. STA remains the final judge; PreSTA is an early warning.

## Next

Graph neural network on the netlist (per-path slack), clock-aware synthesis, post-layout prediction,
more real designs.

## Author

Divya Gupta, B.Tech ECE (VLSI), JIIT Noida. Supervisor: Dr. Archana Pandey.
