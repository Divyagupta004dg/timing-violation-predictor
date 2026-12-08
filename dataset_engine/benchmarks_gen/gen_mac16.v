module gen_mac16(input clk, input rst, input [15:0] a, b, output reg [35:0] acc);
  always @(posedge clk) if (rst) acc <= 0; else acc <= acc + a * b;
endmodule
