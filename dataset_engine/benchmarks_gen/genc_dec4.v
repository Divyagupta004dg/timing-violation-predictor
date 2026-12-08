module genc_dec4(input [3:0] a, input en, output [15:0] y);
  assign y = en ? (16'd1 << a) : 16'd0;
endmodule
