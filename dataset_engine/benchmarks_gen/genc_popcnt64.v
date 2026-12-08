module genc_popcnt64(input [63:0] a, output reg [6:0] y);
  integer i;
  always @(*) begin y = 0; for (i = 0; i < 64; i = i + 1) y = y + a[i]; end
endmodule
