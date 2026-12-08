module gen_mul20(input clk, input rst, input [19:0] a, b, output reg [39:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule
