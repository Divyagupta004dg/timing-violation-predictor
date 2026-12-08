module gen_bshift16(input clk, input rst, input [15:0] a, input [3:0] sh, input dir, output reg [15:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= dir ? (a >> sh) : (a << sh);
endmodule
