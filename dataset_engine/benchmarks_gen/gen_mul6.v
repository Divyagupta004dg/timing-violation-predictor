module gen_mul6(input clk, input rst, input [5:0] a, b, output reg [11:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule
