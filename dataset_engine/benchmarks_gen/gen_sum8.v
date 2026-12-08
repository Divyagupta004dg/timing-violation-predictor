module gen_sum8(input clk, input rst, input [63:0] x, output reg [11:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= x[7:0] + x[15:8] + x[23:16] + x[31:24] + x[39:32] + x[47:40] + x[55:48] + x[63:56];
endmodule
