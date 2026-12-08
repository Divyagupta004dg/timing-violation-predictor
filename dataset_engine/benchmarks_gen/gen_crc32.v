module gen_crc32(input clk, input rst, input [7:0] data, output reg [31:0] crc);
  integer i; reg [31:0] c;
  always @(*) begin
    c = crc;
    for (i = 7; i >= 0; i = i - 1)
      c = (c[31] ^ data[i]) ? ((c << 1) ^ 32'h04C11DB7) : (c << 1);
  end
  always @(posedge clk) if (rst) crc <= 0; else crc <= c;
endmodule
