// 16-bit carry-lookahead adder (4-bit CLA blocks), combinational
module cla4 (input [3:0] a, b, input cin, output [3:0] s, output cout);
  wire [3:0] g = a & b, p = a ^ b;
  wire c1 = g[0] | (p[0] & cin);
  wire c2 = g[1] | (p[1] & g[0]) | (p[1] & p[0] & cin);
  wire c3 = g[2] | (p[2] & g[1]) | (p[2] & p[1] & g[0]) | (p[2] & p[1] & p[0] & cin);
  assign cout = g[3] | (p[3] & g[2]) | (p[3] & p[2] & g[1]) | (p[3] & p[2] & p[1] & g[0]) | (p[3] & p[2] & p[1] & p[0] & cin);
  assign s = p ^ {c3, c2, c1, cin};
endmodule
module cla_adder16 (input [15:0] a, b, input cin, output [15:0] s, output cout);
  wire c4, c8, c12;
  cla4 u0 (a[3:0],   b[3:0],   cin, s[3:0],   c4);
  cla4 u1 (a[7:4],   b[7:4],   c4,  s[7:4],   c8);
  cla4 u2 (a[11:8],  b[11:8],  c8,  s[11:8],  c12);
  cla4 u3 (a[15:12], b[15:12], c12, s[15:12], cout);
endmodule
