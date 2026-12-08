// 8x8 shift-and-add sequential multiplier (8 cycles per product)
module seq_mult8 (
  input clk, input rst, input start, input [7:0] a, b,
  output reg [15:0] p, output reg done);
  reg [15:0] mcand; reg [7:0] mplier; reg [3:0] n; reg busy;
  always @(posedge clk) begin
    if (rst) begin p <= 0; done <= 0; busy <= 0; n <= 0; mcand <= 0; mplier <= 0; end
    else if (start && !busy) begin mcand <= {8'd0, a}; mplier <= b; p <= 0; n <= 0; busy <= 1; done <= 0; end
    else if (busy) begin
      if (mplier[0]) p <= p + mcand;
      mcand <= mcand << 1; mplier <= mplier >> 1; n <= n + 1'b1;
      if (n == 4'd7) begin busy <= 0; done <= 1; end
    end else done <= 0;
  end
endmodule
