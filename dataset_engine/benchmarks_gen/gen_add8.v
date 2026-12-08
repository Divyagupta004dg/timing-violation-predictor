module gen_add8(input clk, input rst, input [7:0] a, b, output reg [8:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a + b;
endmodule
