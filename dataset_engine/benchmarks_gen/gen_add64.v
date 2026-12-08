module gen_add64(input clk, input rst, input [63:0] a, b, output reg [64:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a + b;
endmodule
