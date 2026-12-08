module genc_bshift16(input [15:0] a, input [3:0] sh, output [15:0] y);
  assign y = a << sh;
endmodule
