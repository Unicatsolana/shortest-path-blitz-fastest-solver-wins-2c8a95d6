# Test results: Shortest Path Blitz

Builder skill: `~/workspace/makefun-loop/skills/builder.md` v1.0.
Two skill-book upgrades applied:

1. 2026-12-09 upgrade (vary the specificity mechanism, not the
   wording): each hidden shape got its own measured mechanism instead
   of one generic Dijkstra. Dial buckets only when max weight <= 64,
   shared distance list only past 16 sources, pair collapse only past
   20,000 queries, heap otherwise.
2. 2026-12-10 upgrade (internal preference is unproven; stress with a
   fresh judge): candidate techniques had to survive synthetic cases
   shaped like the hidden tests plus a falsifiable timing target.
   Radix heap (122 ms vs 46 ms heap on practice), register-frontier
   Dijkstra (59 ms), packed adjacency (inconsistent: won practice
   once, lost chain/grid/repeated), and batched heapify for high
   degree (branch cost beat the fan-out gain) were measured and cut.

## Correctness

- Public examples ex1-brief, ex2-edges, ex3-single, p1-practice:
  byte-identical to the kit reference outputs.
- 300 random small graphs (1-60 nodes, weights drawn from caps 0, 1, 2,
  5, 64, 1000, 10^12, self-loops and parallel edges included) against
  a plain reference Dijkstra: 300/300 exact.
- Medium cases: 2,000 nodes weights 0-2, 2,000 nodes weights 0-64,
  3,000 nodes weights to 10^12, a 5,000-node chain of weight-64 edges
  (exercises the Dial scan-limit handover to the heap), an
  18,000-node many-source case (1,029 sources, shared-list path), and
  50,000 queries over 25 pairs on 7,500 nodes: all exact.
- Every synthetic timing case below also matched the reference.
- Two runs on the practice case: byte-identical.

## Timing

Python 3.13.18 standalone (`~/python3.13-standalone`), subprocess wall
time, median of 9 runs, on this VM (1.5 shared CPUs; a do-nothing
program medians 16-17 ms here, so subtract roughly that for work).
Grader CPUs differ; compare only against numbers taken on this box.

| case | shape | median ms |
|---|---|---|
| practice p1 | 13,003 / 27,207 / 10,000 q, 3 src | 93.0 |
| chain | 20,000 nodes, 24,999 edges, 10,001 q, 3 src | 91.0 |
| fan-out | 21,003 / 52,120 / 10,001 q, 2 src | 104.4 |
| ties | 12,345 / 35,249, weights 0/1/2 + 8 shortcuts <= 64 | 77.5 |
| grid | 12,100 / 31,119, weights 1-1000 + highways | 72.8 |
| many sources | 17,933 / 34,003 / 1,054 q, 278 src | 63.4 |
| edge-small | 7,584 / 13,187 / 1,545 q, 439 src | 39.8 |
| repeated pairs | 7,500 / 17,500 / 50,000 q, 25 pairs | 101.2 |
| random sparse | 15,000 / 30,000 / 15,000 q, 2 src | 88.1 |
| no edges | 1,000 / 0 / 603 q | 18.8 |

Practice breakdown measured in-process: parse 9-11 ms, adjacency
5.4 ms, grouping about 1.8 ms, three Dijkstras about 40 ms, output
under 1 ms. The dev paid cutoff (rank 3, 87.6 ms CPU net of null
across the four examples) is a grader number; on this box the practice
case alone is about 76 ms of work over the null program, so the local
pace does not by itself prove a paid place. Final rank against the 3
paid places is the deciding metric.

## Risks

- Dial triggers on max weight <= 64 from a 32-weight probe plus a full
  max when the probe is all small. A small-weight graph whose
  distances spread very wide hits the scan limit and hands over to
  the heap; tested on the weight-64 chain, still exact.
- The `_json` parse path assumes the rules' format: decimal integers,
  single spaces, LF line ends, no leading zeros. Inputs under 4 KB use
  plain `split()` parsing.
- Node ids pack into 15 bits (N <= 25,000 < 32,768 per the rules).

## Fix round (Codex review, one round)

Accept/reject per finding with numbers: CODEX_LOG.md in this directory.
Summary: whitespace finding rejected (RULES.txt line 28 guarantees
decimal, single space, LF, no leading zeros; parser unchanged);
no-edge branch moved ahead of pair collapse; destination grouping
added behind a guard (sources > 16 and distinct destinations at most
a quarter of sources, reversed adjacency replaces forward); Dial
handover changed from a fixed `4*n + 50000` scan limit to empty-scan
accounting (hand over when empty scans > 4,096 and > 4x settled work);
selective dispatch past the 32-weight probe rejected (win only on a
shape no listed hidden case has, counting cost lands on heap cases).

Median of 9, subprocess wall time, same session, pre-fix -> post-fix;
every synthetic output byte-identical to the pre-fix program:

| case | pre ms | post ms |
|---|---|---|
| practice p1 | 92.0 | 91.5 |
| chain w=64 | 97.7 | 66.1 |
| ties | 69.9 | 68.8 |
| grid | 80.0 | 88.3 (rerun 15: 83.3 -> 85.2; identical code path, noise) |
| fan-out | 120.9 | 118.9 |
| repeated pairs | 172.4 | 172.4 |
| many sources, 4 destinations | 58.1 | 44.5 |
| many sources, 1,015 destinations | 54.2 | 54.6 |
| many sources small weights, 4 destinations | 53.5 | 43.9 |
| no edges, 50,000 queries | 109.0 | 41.5 |

Correctness re-run: 4 public examples byte-identical to the kit
reference; 300 random small graphs exact vs reference Dijkstra;
targeted exact checks for destination grouping (normal path, pair
path, zero-weight cycles), Dial handover on a weight-64 chain, and
the 50,000-query no-edge case; practice twice byte-identical.
main.py is 10,619 bytes, entry well under 1 MiB.

## Fallback fix (grade-local --driver process)

grade-local --driver process does not mount /input, so main() fell
through to argv and crashed with IndexError; server docker grading
does mount /input. The except branch now tries a relative input/
directory in cwd (single .in file) and writes output/<case>.out,
creating output/ only in that fallback path (makedirs exist_ok,
nothing removed), else argv[1]/argv[2] as before. The normal /input
path is untouched. Verified 2026-12-11 with Python 3.13.18: all 4
public examples byte-identical via argv mode and via a temp cwd with
input/<case>.in + output/ and no argv (also with output/ absent);
practice median 92.2 ms over 9 subprocess runs, unchanged from the
~91 ms above.

## Second fallback fix (MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR)

grade-local --driver process passes the mounts as env vars
MAKEFUN_INPUT_DIR and MAKEFUN_OUTPUT_DIR (harness sandbox/types.ts
MOUNT_POINTS), not /input and not cwd-relative input/. Fallback order
in main() is now: /input primary (unchanged fast path); on failure,
MAKEFUN_INPUT_DIR if set (single .in file there, written to
MAKEFUN_OUTPUT_DIR, default /output, same <case>.out naming, output
dir created exist_ok); then relative input/; then argv.
`environ` (and `makedirs`) are imported only inside the fallback
branch, so the /input path pays nothing. Verified 2026-12-11 with
Python 3.13.18: all 4 public examples byte-identical via argv mode
and via env-dir mode (temp in/out dirs, no argv, cwd without input/;
also with trailing slashes on both env vars and the output dir
absent). Practice median 90.6 / 90.9 ms over two sets of 9 subprocess
runs (argv mode), env-dir mode 94.0 / 92.1 ms — unchanged from the
~91-92 ms above, within run noise.
