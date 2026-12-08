module gen_fsm16(input clk, input rst, input din, output hit);
  reg [3:0] st;
  assign hit = (st == 4'd15);
  always @(posedge clk)
    if (rst) st <= 0;
    else case (st)
      4'd0: st <= din ? 4'd1 : 4'd2;
      4'd1: st <= din ? 4'd6 : 4'd5;
      4'd2: st <= din ? 4'd11 : 4'd8;
      4'd3: st <= din ? 4'd0 : 4'd11;
      4'd4: st <= din ? 4'd5 : 4'd14;
      4'd5: st <= din ? 4'd10 : 4'd1;
      4'd6: st <= din ? 4'd15 : 4'd4;
      4'd7: st <= din ? 4'd4 : 4'd7;
      4'd8: st <= din ? 4'd9 : 4'd10;
      4'd9: st <= din ? 4'd14 : 4'd13;
      4'd10: st <= din ? 4'd3 : 4'd0;
      4'd11: st <= din ? 4'd8 : 4'd3;
      4'd12: st <= din ? 4'd13 : 4'd6;
      4'd13: st <= din ? 4'd2 : 4'd9;
      4'd14: st <= din ? 4'd7 : 4'd12;
      4'd15: st <= din ? 4'd12 : 4'd15;
      default: st <= 0;
    endcase
endmodule
