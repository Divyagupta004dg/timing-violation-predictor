module gen_fsm4(input clk, input rst, input din, output hit);
  reg [1:0] st;
  assign hit = (st == 2'd3);
  always @(posedge clk)
    if (rst) st <= 0;
    else case (st)
      2'd0: st <= din ? 2'd1 : 2'd2;
      2'd1: st <= din ? 2'd2 : 2'd1;
      2'd2: st <= din ? 2'd3 : 2'd0;
      2'd3: st <= din ? 2'd0 : 2'd3;
      default: st <= 0;
    endcase
endmodule
