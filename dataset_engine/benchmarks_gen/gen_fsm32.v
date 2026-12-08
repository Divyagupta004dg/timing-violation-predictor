module gen_fsm32(input clk, input rst, input din, output hit);
  reg [4:0] st;
  assign hit = (st == 5'd31);
  always @(posedge clk)
    if (rst) st <= 0;
    else case (st)
      5'd0: st <= din ? 5'd1 : 5'd2;
      5'd1: st <= din ? 5'd6 : 5'd5;
      5'd2: st <= din ? 5'd11 : 5'd8;
      5'd3: st <= din ? 5'd16 : 5'd11;
      5'd4: st <= din ? 5'd21 : 5'd14;
      5'd5: st <= din ? 5'd26 : 5'd17;
      5'd6: st <= din ? 5'd31 : 5'd20;
      5'd7: st <= din ? 5'd4 : 5'd23;
      5'd8: st <= din ? 5'd9 : 5'd26;
      5'd9: st <= din ? 5'd14 : 5'd29;
      5'd10: st <= din ? 5'd19 : 5'd0;
      5'd11: st <= din ? 5'd24 : 5'd3;
      5'd12: st <= din ? 5'd29 : 5'd6;
      5'd13: st <= din ? 5'd2 : 5'd9;
      5'd14: st <= din ? 5'd7 : 5'd12;
      5'd15: st <= din ? 5'd12 : 5'd15;
      5'd16: st <= din ? 5'd17 : 5'd18;
      5'd17: st <= din ? 5'd22 : 5'd21;
      5'd18: st <= din ? 5'd27 : 5'd24;
      5'd19: st <= din ? 5'd0 : 5'd27;
      5'd20: st <= din ? 5'd5 : 5'd30;
      5'd21: st <= din ? 5'd10 : 5'd1;
      5'd22: st <= din ? 5'd15 : 5'd4;
      5'd23: st <= din ? 5'd20 : 5'd7;
      5'd24: st <= din ? 5'd25 : 5'd10;
      5'd25: st <= din ? 5'd30 : 5'd13;
      5'd26: st <= din ? 5'd3 : 5'd16;
      5'd27: st <= din ? 5'd8 : 5'd19;
      5'd28: st <= din ? 5'd13 : 5'd22;
      5'd29: st <= din ? 5'd18 : 5'd25;
      5'd30: st <= din ? 5'd23 : 5'd28;
      5'd31: st <= din ? 5'd28 : 5'd31;
      default: st <= 0;
    endcase
endmodule
