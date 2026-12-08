// 4-requester round-robin arbiter
module rr_arbiter4 (input clk, input rst, input [3:0] req, output reg [3:0] grant);
  reg [1:0] last;
  reg [3:0] g;
  integer i;
  always @(*) begin
    g = 4'b0;
    for (i = 1; i <= 4; i = i + 1)
      if (g == 4'b0 && req[(last + i) % 4]) g[(last + i) % 4] = 1'b1;
  end
  always @(posedge clk) begin
    if (rst) begin grant <= 0; last <= 2'd3; end
    else begin
      grant <= g;
      if (g[0]) last <= 2'd0; else if (g[1]) last <= 2'd1; else if (g[2]) last <= 2'd2; else if (g[3]) last <= 2'd3;
    end
  end
endmodule
