module genc_alu16(input [2:0] op, input [15:0] a, b, output reg [15:0] y);
  always @(*) case (op)
    3'd0: y = a + b;  3'd1: y = a - b;  3'd2: y = a & b;  3'd3: y = a | b;
    3'd4: y = a ^ b;  3'd5: y = a << b[2:0];  3'd6: y = a >> b[2:0];  default: y = ~a;
  endcase
endmodule
