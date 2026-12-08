// UART transmitter: 8N1, configurable baud divider
module uart_tx #(parameter DIV = 16'd434) (
  input clk, input rst, input start, input [7:0] data,
  output reg tx, output busy);
  reg [15:0] cnt; reg [3:0] bitn; reg [9:0] sh; reg run;
  assign busy = run;
  always @(posedge clk) begin
    if (rst) begin tx <= 1'b1; run <= 1'b0; cnt <= 0; bitn <= 0; sh <= 10'h3FF; end
    else if (!run && start) begin sh <= {1'b1, data, 1'b0}; run <= 1'b1; cnt <= 0; bitn <= 0; end
    else if (run) begin
      if (cnt == DIV) begin
        cnt <= 0; tx <= sh[0]; sh <= {1'b1, sh[9:1]}; bitn <= bitn + 1'b1;
        if (bitn == 4'd9) run <= 1'b0;
      end else cnt <= cnt + 1'b1;
    end
  end
endmodule
