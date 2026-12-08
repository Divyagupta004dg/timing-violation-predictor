module genc_prienc8(input [7:0] a, output reg [2:0] y, output v);
  integer i;
  assign v = |a;
  always @(*) begin y = 0; for (i = 0; i < 8; i = i + 1) if (a[i]) y = i; end
endmodule
