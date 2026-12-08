module gen_shreg32(input clk, input rst, input d, output reg [31:0] q);
  always @(posedge clk) if (rst) q <= 0; else q <= {q[30:0], d};
endmodule
