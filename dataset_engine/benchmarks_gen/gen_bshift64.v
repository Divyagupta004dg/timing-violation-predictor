module gen_bshift64(input clk, input rst, input [63:0] a, input [5:0] sh, input dir, output reg [63:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= dir ? (a >> sh) : (a << sh);
endmodule
