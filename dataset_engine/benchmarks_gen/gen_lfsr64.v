module gen_lfsr64(input clk, input rst, output reg [63:0] q);
  always @(posedge clk) if (rst) q <= 1; else q <= {q[62:0], q[63] ^ q[62] ^ q[60] ^ q[59]};
endmodule
