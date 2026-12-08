module gen_mul24(input clk, input rst, input [23:0] a, b, output reg [47:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule
