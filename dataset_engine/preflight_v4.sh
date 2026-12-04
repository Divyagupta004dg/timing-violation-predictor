#!/bin/bash
# Synthesis-only check for every design in benchmarks_v4.csv.
# Writes netlists to reports/v4/ and a summary table to preflight_v4.txt
cd ~/timing_predictor
LIB=$(grep -m1 '^LIB=' dataset_engine/run_experiments.sh | cut -d'"' -f2)
MAN=dataset_engine/benchmarks_v4.csv
SUM=dataset_engine/preflight_v4.txt
mkdir -p reports/v4
printf "%-14s %-6s %7s %10s %6s %5s %s\n" design status cells area depth ff clock > $SUM
tail -n +2 $MAN | while IFS=, read -r NAME SOURCE FILES TOP CLK INC; do
  INCF=""; [ -n "$INC" ] && INCF="-I$INC"
  NL=reports/v4/${NAME}_netlist.v; SL=reports/v4/synth_${NAME}.log
  timeout 900 yosys -p "read_verilog $INCF $FILES; hierarchy -check -top $TOP; flatten; proc; opt; memory; opt; techmap; opt; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; ltp -noff; write_verilog -noattr $NL" > $SL 2>&1 < /dev/null
  if [ $? -ne 0 ]; then printf "%-14s %-6s\n" $NAME FAIL >> $SUM; echo "FAIL: $NAME"; continue; fi
  CELLS=$(grep "Number of cells:" $SL | tail -1 | awk '{print $NF}')
  AREA=$(grep "Chip area for module" $SL | tail -1 | awk '{print $NF}')
  DEPTH=$(grep -o "length=[0-9]*" $SL | tail -1 | cut -d= -f2)
  FF=$(grep -cE "^\s*sky130_fd_sc_hd__(df|edf|sdf)" $NL)
  if [ "$CLK" = "none" ]; then CK=virtual
  elif grep -qE "^\s*input .*\b$CLK\b" $NL; then CK=ok
  else CK=MISSING:$CLK; fi
  printf "%-14s %-6s %7s %10s %6s %5s %s\n" $NAME OK "$CELLS" "$AREA" "$DEPTH" "$FF" "$CK" >> $SUM
  echo "done: $NAME"
done
column -t $SUM
