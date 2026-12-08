// Combinational CRC-32 over a 32-bit word (one step per bit, unrolled)
module crc_check32 (input [31:0] crc_in, input [31:0] data, output reg [31:0] crc_out);
  integer i;
  reg [31:0] c;
  always @(*) begin
    c = crc_in;
    for (i = 31; i >= 0; i = i - 1)
      c = (c[31] ^ data[i]) ? ((c << 1) ^ 32'h04C11DB7) : (c << 1);
    crc_out = c;
  end
endmodule
