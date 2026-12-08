module genc_cmp32(input [31:0] a, b, output gt, eq, lt);
  assign gt = a > b; assign eq = a == b; assign lt = a < b;
endmodule
