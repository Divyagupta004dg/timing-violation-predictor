// 4 push-button debouncers with 16-bit stability counters
module debounce4 (input clk, input rst, input [3:0] btn, output reg [3:0] clean);
  reg [15:0] c0, c1, c2, c3; reg [3:0] s1, s2;
  always @(posedge clk) begin
    if (rst) begin s1 <= 0; s2 <= 0; clean <= 0; c0 <= 0; c1 <= 0; c2 <= 0; c3 <= 0; end
    else begin
      s1 <= btn; s2 <= s1;
      if (s2[0] != clean[0]) begin c0 <= c0 + 1'b1; if (&c0) begin clean[0] <= s2[0]; c0 <= 0; end end else c0 <= 0;
      if (s2[1] != clean[1]) begin c1 <= c1 + 1'b1; if (&c1) begin clean[1] <= s2[1]; c1 <= 0; end end else c1 <= 0;
      if (s2[2] != clean[2]) begin c2 <= c2 + 1'b1; if (&c2) begin clean[2] <= s2[2]; c2 <= 0; end end else c2 <= 0;
      if (s2[3] != clean[3]) begin c3 <= c3 + 1'b1; if (&c3) begin clean[3] <= s2[3]; c3 <= 0; end end else c3 <= 0;
    end
  end
endmodule
