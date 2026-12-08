module gen_mul4(input clk, input rst, input [3:0] a, b, output reg [7:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule
