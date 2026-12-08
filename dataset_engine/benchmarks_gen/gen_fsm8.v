module gen_fsm8(input clk, input rst, input din, output hit);
  reg [2:0] st;
  assign hit = (st == 3'd7);
  always @(posedge clk)
    if (rst) st <= 0;
    else case (st)
      3'd0: st <= din ? 3'd1 : 3'd2;
      3'd1: st <= din ? 3'd6 : 3'd5;
      3'd2: st <= din ? 3'd3 : 3'd0;
      3'd3: st <= din ? 3'd0 : 3'd3;
      3'd4: st <= din ? 3'd5 : 3'd6;
      3'd5: st <= din ? 3'd2 : 3'd1;
      3'd6: st <= din ? 3'd7 : 3'd4;
      3'd7: st <= din ? 3'd4 : 3'd7;
      default: st <= 0;
    endcase
endmodule
