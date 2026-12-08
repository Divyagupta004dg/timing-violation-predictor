module genc_dec6(input [5:0] a, input en, output [63:0] y);
  assign y = en ? (64'd1 << a) : 64'd0;
endmodule
