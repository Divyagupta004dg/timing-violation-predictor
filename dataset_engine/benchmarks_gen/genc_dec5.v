module genc_dec5(input [4:0] a, input en, output [31:0] y);
  assign y = en ? (32'd1 << a) : 32'd0;
endmodule
