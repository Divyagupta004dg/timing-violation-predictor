module gen_add32(input clk, input rst, input [31:0] a, b, output reg [32:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a + b;
endmodule
