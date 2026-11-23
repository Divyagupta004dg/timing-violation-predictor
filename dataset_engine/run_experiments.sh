#!/bin/bash
cd ~/timing_predictor
LIB="/home/divya/pdk/volare/sky130/versions/bdc9412b3e468c102d01b7cf6337be06ec6e9c9a/volare/sky130/versions/bdc9412b3e468c102d01b7cf6337be06ec6e9c9a/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
OUT=dataset_engine/timing_dataset_v2.csv
LOG=dataset_engine/failed_designs.log
: > $LOG
echo "design,source,clock_period_ns,input_delay,output_delay,cell_count,chip_area,wns,tns,worst_slack,setup_violated" > $OUT
tail -n +2 dataset_engine/benchmarks.csv | while IFS=, read -r NAME SOURCE FILES TOP CLK; do
  timeout 600 yosys -p "read_verilog $FILES; hierarchy -check -top $TOP; flatten; proc; opt; techmap; opt; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog -noattr reports/${NAME}_netlist.v" > reports/synth_${NAME}.log 2>&1 < /dev/null
  if [ $? -ne 0 ]; then echo "$NAME synth failed" >> $LOG; continue; fi
  CELLS=$(grep "Number of cells:" reports/synth_${NAME}.log | tail -1 | awk '{print $NF}')
  AREA=$(grep "Chip area for module" reports/synth_${NAME}.log | tail -1 | awk '{print $NF}')
  for P in 0.5 1.0 1.5 2.0 3.0 5.0 8.0 12.0; do
    for D in 0.1 0.3 0.5; do
      cat > /tmp/b.tcl << STAEOF
read_liberty $LIB
read_verilog reports/${NAME}_netlist.v
link_design $TOP
create_clock -name clk -period $P [get_ports $CLK]
set_input_delay $D -clock clk [all_inputs]
set_output_delay $D -clock clk [all_outputs]
report_wns
report_tns
report_worst_slack -max
exit
STAEOF
      STA_OUT=$(timeout 120 sta /tmp/b.tcl 2>/dev/null < /dev/null)
      WNS=$(echo "$STA_OUT" | grep "^wns" | awk '{print $3}')
      TNS=$(echo "$STA_OUT" | grep "^tns" | awk '{print $3}')
      WS=$(echo "$STA_OUT" | grep "^worst slack" | awk '{print $4}')
      if [ -z "$WNS" ]; then echo "$NAME sta failed P=$P D=$D" >> $LOG; continue; fi
      if (( $(echo "$WNS < 0" | bc -l) )); then V=1; else V=0; fi
      echo "$NAME,$SOURCE,$P,$D,$D,$CELLS,$AREA,$WNS,$TNS,$WS,$V" >> $OUT
    done
  done
  echo "done: $NAME"
done
