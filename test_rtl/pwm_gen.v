// 3-channel PWM generator with 10-bit duty cycles
module pwm_gen (
  input clk, input rst, input [9:0] duty0, duty1, duty2,
  output reg [2:0] pwm);
  reg [9:0] cnt;
  always @(posedge clk) begin
    if (rst) begin cnt <= 0; pwm <= 0; end
    else begin
      cnt <= cnt + 1'b1;
      pwm[0] <= (cnt < duty0); pwm[1] <= (cnt < duty1); pwm[2] <= (cnt < duty2);
    end
  end
endmodule
