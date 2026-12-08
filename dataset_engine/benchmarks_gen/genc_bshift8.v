module genc_bshift8(input [7:0] a, input [2:0] sh, output [7:0] y);
  assign y = a << sh;
endmodule
