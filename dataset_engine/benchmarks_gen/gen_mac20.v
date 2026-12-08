module gen_mac20(input clk, input rst, input [19:0] a, b, output reg [43:0] acc);
  always @(posedge clk) if (rst) acc <= 0; else acc <= acc + a * b;
endmodule
