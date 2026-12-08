module gen_mul16(input clk, input rst, input [15:0] a, b, output reg [31:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule
