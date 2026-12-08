module genc_parity32(input [31:0] a, output y);
  assign y = ^a;
endmodule
