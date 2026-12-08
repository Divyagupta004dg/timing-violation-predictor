module gen_crc16(input clk, input rst, input [7:0] data, output reg [15:0] crc);
  integer i; reg [15:0] c;
  always @(*) begin
    c = crc;
    for (i = 7; i >= 0; i = i - 1)
      c = (c[15] ^ data[i]) ? ((c << 1) ^ 16'h1021) : (c << 1);
  end
  always @(posedge clk) if (rst) crc <= 0; else crc <= c;
endmodule
