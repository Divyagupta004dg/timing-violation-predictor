module gen_cmp32(input clk, input rst, input [31:0] a, b, c, d, output reg [31:0] mx);
  wire [31:0] m1 = (a > b) ? a : b;
  wire [31:0] m2 = (c > d) ? c : d;
  always @(posedge clk) if (rst) mx <= 0; else mx <= (m1 > m2) ? m1 : m2;
endmodule
