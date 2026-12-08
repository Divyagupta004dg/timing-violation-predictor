module gen_shreg128(input clk, input rst, input d, output reg [127:0] q);
  always @(posedge clk) if (rst) q <= 0; else q <= {q[126:0], d};
endmodule
