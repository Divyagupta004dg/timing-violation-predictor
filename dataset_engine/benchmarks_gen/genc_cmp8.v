module genc_cmp8(input [7:0] a, b, output gt, eq, lt);
  assign gt = a > b; assign eq = a == b; assign lt = a < b;
endmodule
