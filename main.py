from _heapq import heappop, heappush, heapreplace
from _json import make_scanner
from os import _exit, listdir
from sys import argv

# Exact directed shortest paths, one case per run. Queries are grouped
# by source (repeated pairs collapse first when there are many queries),
# then each source runs one Dijkstra that stops when its targets settle.
# With many sources but at most a quarter as many distinct destinations,
# the grouping flips: reversed adjacency, one run per destination.
# Small integer weights use Dial buckets instead of the heap, handing
# over to the heap when empty-bucket scans dominate settled work; many
# sources share one distance list, reset through the touched nodes, so
# no fresh N-list is allocated per source.


class _Scan:
    object_hook = None
    parse_int = int
    parse_float = float
    parse_constant = lambda s: 0
    strict = True
    object_pairs_hook = None


def heap_run(adj, n, src, targets):
    dist = [None] * n
    dist[src] = 0
    flag = bytearray(n)
    for t in targets:
        flag[t] = 1
    rem = len(targets)
    heap = [src]
    while heap:
        e = heap[0]
        u = e & 32767
        d = e >> 15
        if d != dist[u]:
            heappop(heap)
            continue
        if flag[u]:
            rem -= 1
            if not rem:
                break
        used = False
        for v, w in adj[u]:
            nd = d + w
            dv = dist[v]
            if dv is None or nd < dv:
                dist[v] = nd
                if used:
                    heappush(heap, (nd << 15) | v)
                else:
                    heapreplace(heap, (nd << 15) | v)
                    used = True
        if not used:
            heappop(heap)
    return dist


def dial_run(adj, n, src, targets, max_w):
    dist = [None] * n
    dist[src] = 0
    flag = bytearray(n)
    for t in targets:
        flag[t] = 1
    rem = len(targets)
    size = 1
    while size <= max_w:
        size <<= 1
    mask = size - 1
    buckets = [[] for _ in range(size)]
    buckets[0].append(src)
    queued = 1
    cur = 0
    settled = 0
    empty = 0
    while queued:
        bucket = buckets[cur & mask]
        if bucket:
            # Bucket size overcounts settled nodes by the stale entries
            # in it; that only delays the handover below, never forces
            # an early one, and costs one add per bucket, not per node.
            settled += len(bucket)
            while bucket:
                u = bucket.pop()
                queued -= 1
                if dist[u] != cur:
                    continue
                if flag[u]:
                    rem -= 1
                    if not rem:
                        return dist
                for v, w in adj[u]:
                    nd = cur + w
                    dv = dist[v]
                    if dv is None or nd < dv:
                        dist[v] = nd
                        buckets[nd & mask].append(v)
                        queued += 1
        else:
            empty += 1
            if empty > 4096 and empty > settled << 2:
                # Distances are spread far past the bucket scan; hand
                # the live frontier to the heap instead of scanning
                # empty space.
                heap = []
                for idx, bucket in enumerate(buckets):
                    want = cur + ((idx - cur) & mask)
                    for u in bucket:
                        if dist[u] == want:
                            heap.append((want << 15) | u)
                heap.sort()
                while heap:
                    e = heap[0]
                    u = e & 32767
                    d = e >> 15
                    if d != dist[u]:
                        heappop(heap)
                        continue
                    if flag[u]:
                        rem -= 1
                        if not rem:
                            break
                    used = False
                    for v, w in adj[u]:
                        nd = d + w
                        dv = dist[v]
                        if dv is None or nd < dv:
                            dist[v] = nd
                            if used:
                                heappush(heap, (nd << 15) | v)
                            else:
                                heapreplace(heap, (nd << 15) | v)
                                used = True
                    if not used:
                        heappop(heap)
                return dist
        cur += 1
    return dist


def reuse_run(adj, dist, flag, src, targets):
    # dist/flag arrive all-clear and leave dirty; the caller reads the
    # answers, then clears dist through touched and flag through targets.
    for t in targets:
        flag[t] = 1
    rem = len(targets)
    dist[src] = 0
    touched = [src]
    heap = [src]
    while heap:
        e = heap[0]
        u = e & 32767
        d = e >> 15
        if d != dist[u]:
            heappop(heap)
            continue
        if flag[u]:
            rem -= 1
            if not rem:
                break
        used = False
        for v, w in adj[u]:
            nd = d + w
            dv = dist[v]
            if dv is None or nd < dv:
                if dv is None:
                    touched.append(v)
                dist[v] = nd
                if used:
                    heappush(heap, (nd << 15) | v)
                else:
                    heapreplace(heap, (nd << 15) | v)
                    used = True
        if not used:
            heappop(heap)
    return touched


def main():
    try:
        name = listdir("/input")[0]
        inp = "/input/" + name
        out = "/output/" + (name[:-3] + ".out" if name.endswith(".in")
                            else name + ".out")
    except Exception:
        # No /input mount (grade-local --driver process passes the
        # mounts as MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR env vars):
        # try those, then a relative input/ dir in cwd, else argv paths.
        from os import environ, makedirs
        inp = None
        env_in = environ.get("MAKEFUN_INPUT_DIR")
        if env_in:
            try:
                name = [n for n in listdir(env_in)
                        if n.endswith(".in")][0]
            except Exception:
                pass
            else:
                env_out = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
                inp = env_in.rstrip("/") + "/" + name
                out = env_out.rstrip("/") + "/" + name[:-3] + ".out"
                makedirs(env_out, exist_ok=True)
        if inp is None:
            try:
                name = [n for n in listdir("input")
                        if n.endswith(".in")][0]
            except Exception:
                inp, out = argv[1], argv[2]
            else:
                inp = "input/" + name
                out = "output/" + name[:-3] + ".out"
                makedirs("output", exist_ok=True)
    with open(inp, "rb") as f:
        data = f.read()
    if len(data) < 4096:
        a = list(map(int, data.split()))
    else:
        body = data.decode().translate({32: 44, 10: 44})
        if body[-1] == ",":
            body = body[:-1]
        a = make_scanner(_Scan())("[" + body + "]", 0)[0]
    n, m, q = a[0], a[1], a[2]
    base = 3 + 3 * m
    ss = a[base::2]
    ts = a[base + 1::2]

    pairs = None
    pair_ans = None
    ans = None
    groups = {}
    if m == 0:
        ans = [0 if s == t else -1 for s, t in zip(ss, ts)]
    elif q > 20000:
        pairs = list(zip(ss, ts))
        pair_ans = {}
        get = groups.get
        for s, t in set(pairs):
            if s == t:
                pair_ans[(s, t)] = "0"
            else:
                hits = get(s)
                if hits is None:
                    groups[s] = [t]
                else:
                    hits.append(t)
    else:
        ans = [0] * q
        get = groups.get
        for i, (s, t) in enumerate(zip(ss, ts)):
            if s == t:
                continue
            hits = get(s)
            if hits is None:
                groups[s] = [(t, i)]
            else:
                hits.append((t, i))

    rev = False
    if len(groups) > 16:
        # Flip to destination grouping only when distinct destinations
        # are at most a quarter of the sources; counting stops as soon
        # as that stops being possible, so the check stays cheap when
        # destinations are spread out.
        limit = len(groups) // 4
        dests = set()
        for hits in groups.values():
            for hit in hits:
                dests.add(hit if pairs is not None else hit[0])
                if len(dests) > limit:
                    break
            if len(dests) > limit:
                break
        if dests and len(dests) <= limit:
            flipped = {}
            get = flipped.get
            if pairs is not None:
                for s, hits in groups.items():
                    for t in hits:
                        back = get(t)
                        if back is None:
                            flipped[t] = [s]
                        else:
                            back.append(s)
            else:
                for s, hits in groups.items():
                    for t, i in hits:
                        back = get(t)
                        if back is None:
                            flipped[t] = [(s, i)]
                        else:
                            back.append((s, i))
            groups = flipped
            rev = True

    if groups:
        ws = a[5:base:3]
        adj = [[] for _ in range(n)]
        if rev:
            for u, v, w in zip(a[3:base:3], a[4:base:3], ws):
                adj[v].append((u, w))
        else:
            for u, v, w in zip(a[3:base:3], a[4:base:3], ws):
                adj[u].append((v, w))
        many = len(groups) > 16
        max_w = 65
        if not many and m and max(ws[:32]) <= 64:
            max_w = max(ws)
        shared_dist = [None] * n if many else None
        shared_flag = bytearray(n) if many else None
        for src, hits in groups.items():
            targets = hits if pairs is not None else {t for t, i in hits}
            if not adj[src]:
                dist = None
                touched = None
            elif many:
                touched = reuse_run(adj, shared_dist, shared_flag,
                                    src, targets)
                dist = shared_dist
            elif max_w <= 64:
                dist = dial_run(adj, n, src, targets, max_w)
                touched = None
            else:
                dist = heap_run(adj, n, src, targets)
                touched = None
            if pairs is not None:
                if dist is None:
                    for t in targets:
                        pair_ans[(t, src) if rev else (src, t)] = "-1"
                else:
                    for t in targets:
                        d = dist[t]
                        pair_ans[(t, src) if rev else (src, t)] = (
                            "-1" if d is None else str(d))
            elif dist is None:
                for t, i in hits:
                    ans[i] = -1
            else:
                for t, i in hits:
                    d = dist[t]
                    ans[i] = -1 if d is None else d
            if touched is not None:
                for u in touched:
                    shared_dist[u] = None
                for t in targets:
                    shared_flag[t] = 0

    if pairs is not None:
        text = "\n".join(map(pair_ans.__getitem__, pairs))
    else:
        text = "\n".join(map(str, ans))
    with open(out, "wb") as f:
        f.write(text.encode())
        f.write(b"\n")
    _exit(0)


main()
