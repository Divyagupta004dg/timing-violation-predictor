module gen_mac8(input clk, input rst, input [7:0] a, b, output reg [19:0] acc);
  always @(posedge clk) if (rst) acc <= 0; else acc <= acc + a * b;
endmodule
