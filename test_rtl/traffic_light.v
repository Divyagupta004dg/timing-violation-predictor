// Traffic light controller with pedestrian request and timers
module traffic_light (
  input clk, input rst, input ped_req,
  output reg [2:0] main_light, output reg [2:0] side_light, output reg walk);
  localparam MG = 2'd0, MY = 2'd1, SG = 2'd2, SY = 2'd3;
  reg [1:0] st; reg [7:0] t; reg req;
  always @(posedge clk) begin
    if (rst) begin st <= MG; t <= 0; req <= 0; end
    else begin
      if (ped_req) req <= 1'b1;
      t <= t + 1'b1;
      case (st)
        MG: if (t == 8'd200 || (req && t > 8'd50)) begin st <= MY; t <= 0; end
        MY: if (t == 8'd20) begin st <= SG; t <= 0; req <= 1'b0; end
        SG: if (t == 8'd120) begin st <= SY; t <= 0; end
        SY: if (t == 8'd20) begin st <= MG; t <= 0; end
      endcase
    end
  end
  always @(*) begin
    main_light = (st == MG) ? 3'b001 : (st == MY) ? 3'b010 : 3'b100;
    side_light = (st == SG) ? 3'b001 : (st == SY) ? 3'b010 : 3'b100;
    walk = (st == SG);
  end
endmodule
