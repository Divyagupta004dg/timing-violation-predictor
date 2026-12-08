module gen_mul10(input clk, input rst, input [9:0] a, b, output reg [19:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule
