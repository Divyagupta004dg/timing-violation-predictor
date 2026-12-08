// 4-digit BCD counter with 7-segment decoder, combinational decode of all digits
module sevenseg_bcd (input clk, input rst, input en, output reg [27:0] seg);
  reg [3:0] d0, d1, d2, d3;
  function [6:0] dec(input [3:0] v);
    case (v)
      4'd0: dec = 7'b0111111; 4'd1: dec = 7'b0000110; 4'd2: dec = 7'b1011011; 4'd3: dec = 7'b1001111;
      4'd4: dec = 7'b1100110; 4'd5: dec = 7'b1101101; 4'd6: dec = 7'b1111101; 4'd7: dec = 7'b0000111;
      4'd8: dec = 7'b1111111; 4'd9: dec = 7'b1101111; default: dec = 7'b0000000;
    endcase
  endfunction
  always @(posedge clk) begin
    if (rst) begin d0 <= 0; d1 <= 0; d2 <= 0; d3 <= 0; seg <= 0; end
    else begin
      if (en) begin
        if (d0 == 9) begin d0 <= 0;
          if (d1 == 9) begin d1 <= 0;
            if (d2 == 9) begin d2 <= 0; d3 <= (d3 == 9) ? 4'd0 : d3 + 1'b1; end else d2 <= d2 + 1'b1;
          end else d1 <= d1 + 1'b1;
        end else d0 <= d0 + 1'b1;
      end
      seg <= {dec(d3), dec(d2), dec(d1), dec(d0)};
    end
  end
endmodule
