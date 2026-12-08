module gen_mac4(input clk, input rst, input [3:0] a, b, output reg [11:0] acc);
  always @(posedge clk) if (rst) acc <= 0; else acc <= acc + a * b;
endmodule
