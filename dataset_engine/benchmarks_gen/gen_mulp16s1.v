module gen_mulp16s1(input clk, input rst, input [15:0] a, b, output reg [31:0] y);
  reg [15:0] ar [0:0]; reg [15:0] br [0:0]; integer i;
  always @(posedge clk) begin
    ar[0] <= a; br[0] <= b;
    for (i = 1; i < 1; i = i + 1) begin ar[i] <= ar[i-1]; br[i] <= br[i-1]; end
    y <= rst ? 0 : ar[0] * br[0];
  end
endmodule
