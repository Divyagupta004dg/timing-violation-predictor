module gen_lfsr24(input clk, input rst, output reg [23:0] q);
  always @(posedge clk) if (rst) q <= 1; else q <= {q[22:0], q[23] ^ q[22] ^ q[21] ^ q[16]};
endmodule
