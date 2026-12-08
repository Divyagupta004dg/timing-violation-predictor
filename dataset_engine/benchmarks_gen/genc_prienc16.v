module genc_prienc16(input [15:0] a, output reg [3:0] y, output v);
  integer i;
  assign v = |a;
  always @(*) begin y = 0; for (i = 0; i < 16; i = i + 1) if (a[i]) y = i; end
endmodule
