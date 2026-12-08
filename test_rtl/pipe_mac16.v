// 3-stage pipelined 16-bit multiply-accumulate
module pipe_mac16 (
  input clk, input rst, input valid, input [15:0] a, b,
  output reg [39:0] acc);
  reg [15:0] ra, rb; reg [31:0] prod; reg v1, v2;
  always @(posedge clk) begin
    if (rst) begin ra <= 0; rb <= 0; prod <= 0; acc <= 0; v1 <= 0; v2 <= 0; end
    else begin
      ra <= a; rb <= b; v1 <= valid;
      prod <= ra * rb; v2 <= v1;
      if (v2) acc <= acc + prod;
    end
  end
endmodule
