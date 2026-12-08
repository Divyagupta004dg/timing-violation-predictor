module gen_lfsr16(input clk, input rst, output reg [15:0] q);
  always @(posedge clk) if (rst) q <= 1; else q <= {q[14:0], q[15] ^ q[14] ^ q[12] ^ q[3]};
endmodule
