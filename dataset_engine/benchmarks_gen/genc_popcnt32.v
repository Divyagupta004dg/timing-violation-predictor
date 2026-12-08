module genc_popcnt32(input [31:0] a, output reg [5:0] y);
  integer i;
  always @(*) begin y = 0; for (i = 0; i < 32; i = i + 1) y = y + a[i]; end
endmodule
