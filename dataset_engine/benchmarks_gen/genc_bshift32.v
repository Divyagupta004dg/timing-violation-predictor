module genc_bshift32(input [31:0] a, input [4:0] sh, output [31:0] y);
  assign y = a << sh;
endmodule
