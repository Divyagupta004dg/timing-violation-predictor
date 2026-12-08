module gen_cmp16(input clk, input rst, input [15:0] a, b, c, d, output reg [15:0] mx);
  wire [15:0] m1 = (a > b) ? a : b;
  wire [15:0] m2 = (c > d) ? c : d;
  always @(posedge clk) if (rst) mx <= 0; else mx <= (m1 > m2) ? m1 : m2;
endmodule
