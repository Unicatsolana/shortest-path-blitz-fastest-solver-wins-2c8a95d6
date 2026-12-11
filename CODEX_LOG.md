# Codex review log: Shortest Path Blitz fix round

Builder skill: `~/workspace/makefun-loop/skills/builder.md` v1.0.
Review: `~/workspace/makefun-shortest-path-codex-review.txt`.
Timing: Python 3.13.18 standalone, subprocess wall time, median of 9
unless noted, this VM. Synthetic shapes follow TEST_RESULTS.md;
many-source cases are 291 small graphs of 60 nodes (17,460 nodes,
34,047 edges, 1,054 queries, 264 sources), matching the hidden shape
and the 160,000 reach cap. Every synthetic output hash matched the
pre-fix program byte for byte.

| # | finding | verdict | evidence |
|---|---|---|---|
| 1 | Whitespace parsing (lines 180-186) | REJECT | RULES.txt line 28: "Numbers are decimal with no sign or leading zero, separated by one space. Every line ends with LF, the last one included, and there are no blank lines and no other spaces." The `_json` scanner path relies on exactly that contract; a general-whitespace parser would slow every large input to cover inputs the judge guarantees never occur. Parser unchanged. |
| 2 | No-edge branch order (lines 196-209) | ACCEPT | `m == 0` now checked before `q > 20000` pair collapse. Synthetic 25,000 nodes / 0 edges / 50,000 queries: 109.0 ms -> 41.5 ms median of 9, output identical, exact vs reference. |
| 3 | Destination grouping (lines 195-221) | ACCEPT, guarded | Flip to reversed adjacency + one run per destination only when sources > 16 and distinct destinations <= sources/4; destination counting stops early once that is impossible, and reversed adjacency replaces (not adds to) the forward build. Many-source few-destination (264 sources, 4 destinations): 58.1 -> 44.5 ms; small-weight variant 53.5 -> 43.9 ms. Many-destination control (264 sources, 1,015 destinations, no flip): 54.2 -> 54.6 ms. Practice 92.0 -> 91.5, chain and ties improve via finding 4, grid/fan-out/repeated take the identical code path as before (<= 3 sources or no flip) and measured within noise (grid rerun 15: 85.2 vs 83.3 ms). Residual risk: reversed reach is not bounded by the sources' reach cap, so the 4x guard is the only protection against a hub destination whose reversed traversal dwarfs the forward runs. |
| 4 | Dial scan-limit tuning (lines 74, 94-103) | ACCEPT, work-based | Fixed `4*n + 50000` absolute limit replaced by empty-scan accounting: hand over to the heap when empty bucket scans exceed 4,096 and exceed 4x settled work (settled approximated by bucket sizes, one add per bucket; stale entries only delay the handover). Weight-64 chain (20,000 nodes): 94.9 -> 63.7 ms; fixed limit 10,000 gave 64.9 ms; heap-from-start gave 61.9 ms on chain but 78.0 ms on ties vs 69.6 ms, so rejected. Ties: 73.0 -> 69.2 ms in the same run, 69.9 -> 68.8 ms in the final table; no regression. |
| 5 | 32-weight probe selective dispatch (lines 230-231) | REJECT | Potential measured: ties graph plus one irrelevant late self-loop of weight 10^12 drops from Dial to heap, 70.3 -> 80.3 ms, so selective dispatch could recover ~10 ms on that shape. But the hidden ties case already has max weight <= 64 (shortcuts <= 64) and takes Dial today; no listed hidden shape is small-weight with a late huge edge. Recovering it needs a large-edge count on every heap case (measured 0.96-1.51 ms for 27k-36k weights) plus an overflow path in Dial with a per-relaxation branch and merge logic against early stopping and the heap handover. Cost and correctness surface land on cases that exist; the win lands on a shape that does not. Probe unchanged. |

## Verification after the fix round

- Public examples ex1-brief, ex2-edges, ex3-single, p1-practice:
  byte-identical to kit reference outputs.
- 300 random small graphs vs reference Dijkstra: 300/300 exact.
- Targeted exact checks: destination grouping on the normal path
  (small and large weights), destination grouping on the q > 20,000
  pair-collapse path, zero-weight cycles under destination grouping,
  weight-64 chain through the Dial handover, 50,000-query no-edge.
- Practice median of 9: 91.5 ms (pre-fix 92.0 ms same session);
  two practice runs byte-identical.
- main.py 10,619 bytes; entry files total well under 1 MiB.
