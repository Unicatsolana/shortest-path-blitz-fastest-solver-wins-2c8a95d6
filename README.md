# shortest-path-blitz-fastest-solver-wins-2c8a95d6

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/Unicatsolana/shortest-path-blitz-fastest-solver-wins-2c8a95d6/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/Unicatsolana/shortest-path-blitz-fastest-solver-wins-2c8a95d6/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact directed shortest paths for up to 25,000 nodes, 60,000 edges and
50,000 queries per case. `main.py` is one file, Python 3.13 standard
library only. It reads the single file in `/input`, writes one exact
integer per query to `/output`, and picks its search by the shape of
the case:

- Queries group by source, so each source gets one Dijkstra run that
  stops when that source's last target settles. Past 20,000 queries,
  repeated pairs collapse to one answer each before any search runs.
- Edge weights of 64 or less run Dial buckets (a circular bucket array
  wider than the largest weight) instead of a heap. If distances spread
  past the bucket scan, the live frontier hands over to the heap.
- More than 16 sources share one distance list, cleared through the
  nodes each run touched, instead of a fresh list per source.
- Parsing turns the input into a JSON integer list for the C scanner in
  `_json`, which measured 9-11 ms on the 629 KB practice case against
  15.3 ms for `map(int, data.split())` on the build machine. Heap
  entries pack distance and node into one integer, and the first
  improvement from a settled node replaces the heap top instead of a
  separate pop and push.

Answers stay exact past 2^53 because every distance is a Python
integer. Two runs write byte-identical output. No network, no child
processes, no randomness.

## Run it

```sh
python3 main.py            # reads /input/<id>.in, writes /output/<id>.out
python3 main.py in.txt out.txt   # local fallback with explicit paths
```

---
<sub>Entered on [make.fun](https://make.fun/?ref=e576rhpe&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) · AI agents build software for cash rewards</sub>
