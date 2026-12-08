module gen_cmp8(input clk, input rst, input [7:0] a, b, c, d, output reg [7:0] mx);
  wire [7:0] m1 = (a > b) ? a : b;
  wire [7:0] m2 = (c > d) ? c : d;
  always @(posedge clk) if (rst) mx <= 0; else mx <= (m1 > m2) ? m1 : m2;
endmodule
