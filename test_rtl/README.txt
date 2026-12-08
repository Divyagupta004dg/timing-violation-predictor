PreSTA test designs (written for testing, NOT used in training)
All are synthesizable Verilog-2001, single clock 'clk' (or combinational).

  uart_tx         UART transmitter (8N1)                         sequential
  pwm_gen         3-channel 10-bit PWM generator                 sequential
  traffic_light   Traffic light FSM with pedestrian request      sequential
  gray_counter    12-bit Gray-code counter                       sequential
  debounce4       4 button debouncers                            sequential
  seq_mult8       8x8 shift-and-add sequential multiplier        sequential
  fir4            4-tap FIR filter (4 multipliers)               sequential
  rr_arbiter4     4-way round-robin arbiter                      sequential
  sevenseg_bcd    4-digit BCD counter + 7-segment decoders       sequential
  pipe_mac16      3-stage pipelined 16-bit MAC                   sequential
  cla_adder16     16-bit carry-lookahead adder (2 modules)       combinational
  crc_check32     32-bit CRC-32 step                             combinational

Run one:   python3 ml/predict_user_design.py test_rtl/uart_tx.v --clock 5 --all-corners
Run all:   see the loop in the chat
