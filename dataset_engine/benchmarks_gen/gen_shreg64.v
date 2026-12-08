module gen_shreg64(input clk, input rst, input d, output reg [63:0] q);
  always @(posedge clk) if (rst) q <= 0; else q <= {q[62:0], d};
endmodule
