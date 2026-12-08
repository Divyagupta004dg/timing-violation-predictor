module gen_lfsr32(input clk, input rst, output reg [31:0] q);
  always @(posedge clk) if (rst) q <= 1; else q <= {q[30:0], q[31] ^ q[21] ^ q[1] ^ q[0]};
endmodule
