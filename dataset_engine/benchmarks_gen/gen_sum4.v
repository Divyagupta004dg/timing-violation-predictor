module gen_sum4(input clk, input rst, input [31:0] x, output reg [10:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= x[7:0] + x[15:8] + x[23:16] + x[31:24];
endmodule
