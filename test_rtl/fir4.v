// 4-tap FIR filter, 8-bit samples and coefficients
module fir4 (
  input clk, input rst, input signed [7:0] x,
  input signed [7:0] h0, h1, h2, h3, output reg signed [17:0] y);
  reg signed [7:0] d1, d2, d3;
  always @(posedge clk) begin
    if (rst) begin d1 <= 0; d2 <= 0; d3 <= 0; y <= 0; end
    else begin
      d1 <= x; d2 <= d1; d3 <= d2;
      y <= x * h0 + d1 * h1 + d2 * h2 + d3 * h3;
    end
  end
endmodule
