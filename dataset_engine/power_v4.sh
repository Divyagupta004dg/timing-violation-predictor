#!/bin/bash
# Power labels: OpenSTA report_power on every v4 netlist, 3 corners x 4 clocks.
# Default input activity 0.1 (vectorless estimate). One file per design in power_rows/.
cd ~/timing_predictor
ONLY=${1:-}
LIB=$(grep -m1 '^LIB=' dataset_engine/run_experiments.sh | cut -d'"' -f2)
LIBDIR=$(dirname $LIB)
CORNERS="ss_100C_1v60 tt_025C_1v80 ff_n40C_1v95"
PERIODS="2.0 5.0 10.0 20.0"
OUTD=dataset_engine/power_rows; mkdir -p $OUTD
LOG=dataset_engine/failed_power_v4.log; touch $LOG
tail -n +2 dataset_engine/benchmarks_v4.csv | while IFS=, read -r NAME SOURCE FILES TOP CLK INC; do
  [ -n "$ONLY" ] && [ "$NAME" != "$ONLY" ] && continue
  [ -s $OUTD/$NAME.csv ] && { echo "skip (done): $NAME"; continue; }
  NL=reports/v4/${NAME}_netlist.v
  [ -s $NL ] || { echo "$NAME: no netlist" >> $LOG; continue; }
  if [ "$CLK" = "none" ]; then CC='create_clock -name clk -period $P'
  else CC='create_clock -name clk -period $P'" [get_ports $CLK]"; fi
  echo "design,corner,clock_period_ns,p_internal_w,p_switching_w,p_leakage_w,p_total_w" > $OUTD/$NAME.tmp
  for CN in $CORNERS; do
    cat > /tmp/pw4.tcl << STAEOF
read_liberty $LIBDIR/sky130_fd_sc_hd__$CN.lib
read_verilog $NL
link_design $TOP
catch {set_power_activity -input -activity 0.1 -duty 0.5}
foreach P {$PERIODS} {
  $CC
  puts "PROW \$P"
  report_power
}
exit
STAEOF
    timeout 1800 sta /tmp/pw4.tcl 2>/dev/null < /dev/null \
      | awk -v n=$NAME -v c=${CN%%_*} '/^PROW /{p=$2; next} /^Total /{ if ($5 ~ /^[0-9.eE+-]+$/) print n","c","p","$2","$3","$4","$5 }' \
      >> $OUTD/$NAME.tmp
  done
  N=$(($(wc -l < $OUTD/$NAME.tmp)-1))
  [ "$N" -eq 0 ] && echo "$NAME: no power rows" >> $LOG
  mv $OUTD/$NAME.tmp $OUTD/$NAME.csv
  echo "done: $NAME ($N rows)"
done
python3 -c "
import glob, pandas as pd
df = pd.concat([pd.read_csv(f) for f in sorted(glob.glob('dataset_engine/power_rows/*.csv'))])
df.to_csv('dataset_engine/power_v4.csv', index=False)
print('power_v4.csv:', len(df), 'rows,', df.design.nunique(), 'designs')"
