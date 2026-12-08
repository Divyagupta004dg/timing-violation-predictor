module gen_sum16(input clk, input rst, input [127:0] x, output reg [12:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= x[7:0] + x[15:8] + x[23:16] + x[31:24] + x[39:32] + x[47:40] + x[55:48] + x[63:56] + x[71:64] + x[79:72] + x[87:80] + x[95:88] + x[103:96] + x[111:104] + x[119:112] + x[127:120];
endmodule
