module gen_bshift8(input clk, input rst, input [7:0] a, input [2:0] sh, input dir, output reg [7:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= dir ? (a >> sh) : (a << sh);
endmodule
