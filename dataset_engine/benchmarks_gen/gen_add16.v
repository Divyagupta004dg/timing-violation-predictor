module gen_add16(input clk, input rst, input [15:0] a, b, output reg [16:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a + b;
endmodule
