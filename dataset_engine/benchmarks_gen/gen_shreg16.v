module gen_shreg16(input clk, input rst, input d, output reg [15:0] q);
  always @(posedge clk) if (rst) q <= 0; else q <= {q[14:0], d};
endmodule
