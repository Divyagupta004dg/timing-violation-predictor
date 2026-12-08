module genc_prienc32(input [31:0] a, output reg [4:0] y, output v);
  integer i;
  assign v = |a;
  always @(*) begin y = 0; for (i = 0; i < 32; i = i + 1) if (a[i]) y = i; end
endmodule
