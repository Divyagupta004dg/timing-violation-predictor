module gen_cnt48(input clk, input rst, input en, output reg [47:0] q);
  always @(posedge clk) if (rst) q <= 0; else if (en) q <= q + 1'b1;
endmodule
