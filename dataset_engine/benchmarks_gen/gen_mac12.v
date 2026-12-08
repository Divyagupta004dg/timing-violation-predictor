module gen_mac12(input clk, input rst, input [11:0] a, b, output reg [27:0] acc);
  always @(posedge clk) if (rst) acc <= 0; else acc <= acc + a * b;
endmodule
