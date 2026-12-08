module gen_alu12(input clk, input rst, input [2:0] op, input [11:0] a, b, output reg [11:0] y);
  always @(posedge clk)
    if (rst) y <= 0;
    else case (op)
      3'd0: y <= a + b;  3'd1: y <= a - b;  3'd2: y <= a & b;  3'd3: y <= a | b;
      3'd4: y <= a ^ b;  3'd5: y <= a << b[2:0];  3'd6: y <= a >> b[2:0];
      default: y <= (a < b) ? {{(11){1'b0}}, 1'b1} : 12'd0;
    endcase
endmodule
