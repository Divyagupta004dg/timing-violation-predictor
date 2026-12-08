module gen_bshift32(input clk, input rst, input [31:0] a, input [4:0] sh, input dir, output reg [31:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= dir ? (a >> sh) : (a << sh);
endmodule
