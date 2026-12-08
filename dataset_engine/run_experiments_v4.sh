#!/bin/bash
# STA sweep: 16 clocks x 3 I/O delays x 3 corners per design, on preflight netlists.
# One OpenSTA session per design+corner (fast). Usage: ./run_experiments_v4.sh [one_design]
cd ~/timing_predictor
ONLY=${1:-}
LIB=$(grep -m1 '^LIB=' dataset_engine/run_experiments.sh | cut -d'"' -f2)
LIBDIR=$(dirname $LIB)
CORNERS="ss_100C_1v60:100:1.60 tt_025C_1v80:25:1.80 ff_n40C_1v95:-40:1.95"
PERIODS="0.5 0.75 1.0 1.25 1.5 2.0 2.5 3.0 4.0 5.0 6.0 8.0 10.0 12.0 15.0 20.0"
DELAYS="0.1 0.3 0.5"
MAN=dataset_engine/benchmarks_v4.csv
ROWS=dataset_engine/v4_rows; mkdir -p $ROWS
LOG=dataset_engine/failed_designs_v4.log; touch $LOG
RTLOG=dataset_engine/sta_runtime_v4.csv
[ -s $RTLOG ] || echo "design,corner,cells,total_s,rows" > $RTLOG
HDR="design,source,corner,temp_c,voltage,clock_period_ns,input_delay,output_delay,cell_count,chip_area,wns,tns,worst_slack,setup_violated,sta_ms"
tail -n +2 $MAN | while IFS=, read -r NAME SOURCE FILES TOP CLK INC; do
  [ -n "$ONLY" ] && [ "$NAME" != "$ONLY" ] && continue
  [ -s $ROWS/$NAME.csv ] && { echo "skip (done): $NAME"; continue; }
  NL=reports/v4/${NAME}_netlist.v; SL=reports/v4/synth_${NAME}.log
  [ -s $NL ] || { echo "$NAME: no netlist, run preflight_v4.sh" >> $LOG; continue; }
  CELLS=$(grep "Number of cells:" $SL | tail -1 | awk '{print $NF}')
  AREA=$(grep "Chip area for module" $SL | tail -1 | awk '{print $NF}')
  if [ "$CLK" = "none" ]; then CC='create_clock -name clk -period $P'
  else CC='create_clock -name clk -period $P'" [get_ports $CLK]"; fi
  TMP=$ROWS/$NAME.tmp; echo "$HDR" > $TMP
  for C in $CORNERS; do
    IFS=: read -r CN TEMP VOLT <<< "$C"
    cat > /tmp/b4.tcl << STAEOF
read_liberty $LIBDIR/sky130_fd_sc_hd__$CN.lib
read_verilog $NL
link_design $TOP
foreach P {$PERIODS} {
  foreach D {$DELAYS} {
    $CC
    set_input_delay \$D -clock clk [all_inputs]
    set_output_delay \$D -clock clk [all_outputs]
    set t0 [clock milliseconds]
    puts "ROW \$P \$D"
    report_wns
    report_tns
    report_worst_slack -max
    puts "MS [expr {[clock milliseconds] - \$t0}]"
  }
}
exit
STAEOF
    T0=$(date +%s.%N)
    timeout 1800 sta /tmp/b4.tcl 2>/dev/null < /dev/null \
      | awk -f dataset_engine/parse_sta.awk 2>>$LOG \
      | awk -F, -v n=$NAME -v s=$SOURCE -v c=${CN%%_*} -v t=$TEMP -v v=$VOLT -v ce=$CELLS -v ar=$AREA \
          '{print n","s","c","t","v","$1","$2","$2","ce","ar","$3","$4","$5","($5<0?1:0)","$6}' >> $TMP
    T1=$(date +%s.%N)
    N=$(grep -c "^$NAME,.*,${CN%%_*}," $TMP)
    echo "$NAME,${CN%%_*},$CELLS,$(echo "$T1 - $T0" | bc -l | xargs printf "%.2f"),$N" >> $RTLOG
    [ "$N" -eq 0 ] && echo "$NAME: no rows for corner $CN" >> $LOG
  done
  mv $TMP $ROWS/$NAME.csv
  echo "done: $NAME ($(($(wc -l < $ROWS/$NAME.csv)-1)) rows)"
done
python3 - << 'PYEOF'
import glob, pandas as pd
fs = sorted(glob.glob("dataset_engine/v4_rows/*.csv"))
rows = pd.concat([pd.read_csv(f) for f in fs])
feat = pd.read_csv("dataset_engine/features_v4.csv")
df = rows.merge(feat, on="design", how="left")
df.to_csv("dataset_engine/timing_dataset_v4.csv", index=False)
print("timing_dataset_v4.csv:", len(df), "rows,", df.design.nunique(), "designs")
print(df.groupby(["corner", "setup_violated"]).size().unstack().rename(columns={0: "PASS", 1: "VIOLATED"}))
PYEOF
