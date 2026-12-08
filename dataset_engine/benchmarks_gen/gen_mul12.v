module gen_mul12(input clk, input rst, input [11:0] a, b, output reg [23:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule
