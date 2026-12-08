module gen_add24(input clk, input rst, input [23:0] a, b, output reg [24:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a + b;
endmodule
