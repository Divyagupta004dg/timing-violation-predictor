module gen_fifo16x8(input clk, input rst, input wr, rd, input [15:0] din, output reg [15:0] dout, output full, empty);
  reg [15:0] mem [0:7];
  reg [2:0] wp, rp; reg [3:0] cnt;
  assign full = (cnt == 8); assign empty = (cnt == 0);
  always @(posedge clk)
    if (rst) begin wp <= 0; rp <= 0; cnt <= 0; dout <= 0; end
    else begin
      if (wr && !full) begin mem[wp] <= din; wp <= wp + 1'b1; end
      if (rd && !empty) begin dout <= mem[rp]; rp <= rp + 1'b1; end
      cnt <= cnt + (wr && !full) - (rd && !empty);
    end
endmodule
