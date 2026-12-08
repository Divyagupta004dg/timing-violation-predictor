module gen_cnt32(input clk, input rst, input en, output reg [31:0] q);
  always @(posedge clk) if (rst) q <= 0; else if (en) q <= q + 1'b1;
endmodule
