#!/usr/bin/env python3
"""Generate parameterized RTL designs (sequential + combinational) for the PreSTA dataset.
Usage: python3 dataset_engine/gen_designs.py [out_dir] [manifest_to_append]
Each design: one file, top module name = file name.
Sequential designs use clock port 'clk'; combinational ones are marked 'none' (virtual clock)."""
import os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "dataset_engine/benchmarks_gen"
MAN = sys.argv[2] if len(sys.argv) > 2 else "dataset_engine/benchmarks_v4.csv"
designs = []  # (name, clock_port, verilog)

def seq(name, body):
    designs.append((name, "clk", body))
def comb(name, body):
    designs.append((name, "none", body))

# ---------- sequential families ----------
for w in [4, 8, 12, 16, 24, 32, 48, 64]:
    seq(f"gen_add{w}", f"""module gen_add{w}(input clk, input rst, input [{w-1}:0] a, b, output reg [{w}:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a + b;
endmodule""")
for w in [4, 6, 8, 10, 12, 16, 20, 24, 32]:
    seq(f"gen_mul{w}", f"""module gen_mul{w}(input clk, input rst, input [{w-1}:0] a, b, output reg [{2*w-1}:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= a * b;
endmodule""")
for w in [4, 8, 12, 16, 20]:
    seq(f"gen_mac{w}", f"""module gen_mac{w}(input clk, input rst, input [{w-1}:0] a, b, output reg [{2*w+3}:0] acc);
  always @(posedge clk) if (rst) acc <= 0; else acc <= acc + a * b;
endmodule""")
for w in [4, 8, 16, 24, 32, 48, 64]:
    seq(f"gen_cnt{w}", f"""module gen_cnt{w}(input clk, input rst, input en, output reg [{w-1}:0] q);
  always @(posedge clk) if (rst) q <= 0; else if (en) q <= q + 1'b1;
endmodule""")
for n in [8, 16, 32, 64, 128]:
    seq(f"gen_shreg{n}", f"""module gen_shreg{n}(input clk, input rst, input d, output reg [{n-1}:0] q);
  always @(posedge clk) if (rst) q <= 0; else q <= {{q[{n-2}:0], d}};
endmodule""")
LFSR_TAPS = {8: [7, 5, 4, 3], 16: [15, 14, 12, 3], 24: [23, 22, 21, 16], 32: [31, 21, 1, 0], 64: [63, 62, 60, 59]}
for w, t in LFSR_TAPS.items():
    fb = " ^ ".join(f"q[{i}]" for i in t)
    seq(f"gen_lfsr{w}", f"""module gen_lfsr{w}(input clk, input rst, output reg [{w-1}:0] q);
  always @(posedge clk) if (rst) q <= 1; else q <= {{q[{w-2}:0], {fb}}};
endmodule""")
for w in [8, 16, 32, 64]:
    seq(f"gen_cmp{w}", f"""module gen_cmp{w}(input clk, input rst, input [{w-1}:0] a, b, c, d, output reg [{w-1}:0] mx);
  wire [{w-1}:0] m1 = (a > b) ? a : b;
  wire [{w-1}:0] m2 = (c > d) ? c : d;
  always @(posedge clk) if (rst) mx <= 0; else mx <= (m1 > m2) ? m1 : m2;
endmodule""")
for w in [4, 8, 12, 16, 24, 32]:
    seq(f"gen_alu{w}", f"""module gen_alu{w}(input clk, input rst, input [2:0] op, input [{w-1}:0] a, b, output reg [{w-1}:0] y);
  always @(posedge clk)
    if (rst) y <= 0;
    else case (op)
      3'd0: y <= a + b;  3'd1: y <= a - b;  3'd2: y <= a & b;  3'd3: y <= a | b;
      3'd4: y <= a ^ b;  3'd5: y <= a << b[2:0];  3'd6: y <= a >> b[2:0];
      default: y <= (a < b) ? {{{{({w-1}){{1'b0}}}}, 1'b1}} : {w}'d0;
    endcase
endmodule""")
for w, s in [(8, 3), (16, 4), (32, 5), (64, 6)]:
    seq(f"gen_bshift{w}", f"""module gen_bshift{w}(input clk, input rst, input [{w-1}:0] a, input [{s-1}:0] sh, input dir, output reg [{w-1}:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= dir ? (a >> sh) : (a << sh);
endmodule""")
for w, dp in [(8, 4), (8, 8), (16, 8), (16, 16), (32, 8)]:
    ab = (dp - 1).bit_length()
    seq(f"gen_fifo{w}x{dp}", f"""module gen_fifo{w}x{dp}(input clk, input rst, input wr, rd, input [{w-1}:0] din, output reg [{w-1}:0] dout, output full, empty);
  reg [{w-1}:0] mem [0:{dp-1}];
  reg [{ab-1}:0] wp, rp; reg [{ab}:0] cnt;
  assign full = (cnt == {dp}); assign empty = (cnt == 0);
  always @(posedge clk)
    if (rst) begin wp <= 0; rp <= 0; cnt <= 0; dout <= 0; end
    else begin
      if (wr && !full) begin mem[wp] <= din; wp <= wp + 1'b1; end
      if (rd && !empty) begin dout <= mem[rp]; rp <= rp + 1'b1; end
      cnt <= cnt + (wr && !full) - (rd && !empty);
    end
endmodule""")
for n in [4, 8, 16]:
    s = " + ".join(f"x[{8*i+7}:{8*i}]" for i in range(n))
    seq(f"gen_sum{n}", f"""module gen_sum{n}(input clk, input rst, input [{8*n-1}:0] x, output reg [{8 + (n-1).bit_length()}:0] y);
  always @(posedge clk) if (rst) y <= 0; else y <= {s};
endmodule""")
for k in [4, 8, 16, 32]:
    sb = (k - 1).bit_length()
    cases = "\n".join(f"      {sb}'d{i}: st <= din ? {sb}'d{(i*5+1) % k} : {sb}'d{(i*3+2) % k};" for i in range(k))
    seq(f"gen_fsm{k}", f"""module gen_fsm{k}(input clk, input rst, input din, output hit);
  reg [{sb-1}:0] st;
  assign hit = (st == {sb}'d{k-1});
  always @(posedge clk)
    if (rst) st <= 0;
    else case (st)
{cases}
      default: st <= 0;
    endcase
endmodule""")
CRC = {8: "8'h07", 16: "16'h1021", 32: "32'h04C11DB7"}
for w, poly in CRC.items():
    seq(f"gen_crc{w}", f"""module gen_crc{w}(input clk, input rst, input [7:0] data, output reg [{w-1}:0] crc);
  integer i; reg [{w-1}:0] c;
  always @(*) begin
    c = crc;
    for (i = 7; i >= 0; i = i - 1)
      c = (c[{w-1}] ^ data[i]) ? ((c << 1) ^ {poly}) : (c << 1);
  end
  always @(posedge clk) if (rst) crc <= 0; else crc <= c;
endmodule""")
for w, st in [(16, 1), (16, 2), (24, 2)]:
    seq(f"gen_mulp{w}s{st}", f"""module gen_mulp{w}s{st}(input clk, input rst, input [{w-1}:0] a, b, output reg [{2*w-1}:0] y);
  reg [{w-1}:0] ar [0:{st-1}]; reg [{w-1}:0] br [0:{st-1}]; integer i;
  always @(posedge clk) begin
    ar[0] <= a; br[0] <= b;
    for (i = 1; i < {st}; i = i + 1) begin ar[i] <= ar[i-1]; br[i] <= br[i-1]; end
    y <= rst ? 0 : ar[{st-1}] * br[{st-1}];
  end
endmodule""")

# ---------- combinational families ----------
for w in [4, 8, 16, 32, 64]:
    comb(f"genc_add{w}", f"""module genc_add{w}(input [{w-1}:0] a, b, output [{w}:0] y);
  assign y = a + b;
endmodule""")
for w in [4, 6, 8, 12, 16]:
    comb(f"genc_mul{w}", f"""module genc_mul{w}(input [{w-1}:0] a, b, output [{2*w-1}:0] y);
  assign y = a * b;
endmodule""")
for w in [8, 16, 32]:
    comb(f"genc_alu{w}", f"""module genc_alu{w}(input [2:0] op, input [{w-1}:0] a, b, output reg [{w-1}:0] y);
  always @(*) case (op)
    3'd0: y = a + b;  3'd1: y = a - b;  3'd2: y = a & b;  3'd3: y = a | b;
    3'd4: y = a ^ b;  3'd5: y = a << b[2:0];  3'd6: y = a >> b[2:0];  default: y = ~a;
  endcase
endmodule""")
for w in [8, 16, 32, 64]:
    comb(f"genc_cmp{w}", f"""module genc_cmp{w}(input [{w-1}:0] a, b, output gt, eq, lt);
  assign gt = a > b; assign eq = a == b; assign lt = a < b;
endmodule""")
for w, s in [(8, 3), (16, 4), (32, 5), (64, 6)]:
    comb(f"genc_bshift{w}", f"""module genc_bshift{w}(input [{w-1}:0] a, input [{s-1}:0] sh, output [{w-1}:0] y);
  assign y = a << sh;
endmodule""")
for n in [3, 4, 5, 6]:
    comb(f"genc_dec{n}", f"""module genc_dec{n}(input [{n-1}:0] a, input en, output [{2**n-1}:0] y);
  assign y = en ? ({2**n}'d1 << a) : {2**n}'d0;
endmodule""")
for w in [8, 16, 32]:
    ob = (w - 1).bit_length()
    comb(f"genc_prienc{w}", f"""module genc_prienc{w}(input [{w-1}:0] a, output reg [{ob-1}:0] y, output v);
  integer i;
  assign v = |a;
  always @(*) begin y = 0; for (i = 0; i < {w}; i = i + 1) if (a[i]) y = i; end
endmodule""")
for w in [8, 16, 32, 64]:
    ob = w.bit_length()
    comb(f"genc_popcnt{w}", f"""module genc_popcnt{w}(input [{w-1}:0] a, output reg [{ob-1}:0] y);
  integer i;
  always @(*) begin y = 0; for (i = 0; i < {w}; i = i + 1) y = y + a[i]; end
endmodule""")
for w in [8, 16, 32]:
    comb(f"genc_parity{w}", f"""module genc_parity{w}(input [{w-1}:0] a, output y);
  assign y = ^a;
endmodule""")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    have = set()
    if os.path.exists(MAN):
        have = {l.split(",")[0] for l in open(MAN)}
    new = 0
    with open(MAN, "a") as m:
        for name, clk, body in designs:
            path = f"{OUT}/{name}.v"
            open(path, "w").write(body + "\n")
            if name not in have:
                src = "GEN_SEQ" if clk != "none" else "GEN_COMB"
                m.write(f"{name},{src},{path},{name},{clk},\n"); new += 1
    nseq = sum(c != "none" for _, c, _ in designs)
    print(f"{len(designs)} designs written to {OUT} ({nseq} sequential, {len(designs)-nseq} combinational); {new} added to {MAN}")
