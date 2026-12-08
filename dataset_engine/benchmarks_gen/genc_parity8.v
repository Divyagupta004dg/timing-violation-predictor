module genc_parity8(input [7:0] a, output y);
  assign y = ^a;
endmodule
