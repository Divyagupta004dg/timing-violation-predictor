module gen_add48(input clk, input rst, input [47:0] a, b, output reg [48:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a + b;
endmodule
