module genc_parity16(input [15:0] a, output y);
  assign y = ^a;
endmodule
