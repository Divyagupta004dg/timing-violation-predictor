module genc_bshift64(input [63:0] a, input [5:0] sh, output [63:0] y);
  assign y = a << sh;
endmodule
