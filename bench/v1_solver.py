"""v1 (rank 431) exactly as published, refactored to expose solve_batch.

Algorithm untouched: list-based Pareto frontier (bisect merge) for n > 30 and
for small-bound n <= 30, meet-in-the-middle otherwise.  Used as the local
baseline and as the independent list-of-best-pairs reference.
"""
from bisect import bisect_right


def frontier(items, W, tot_v):
    ws = [0]
    vs = [0]
    for w, v in items:
        lim = W - w
        k = bisect_right(ws, lim)
        sw = [x + w for x in ws[:k]]
        sv = [y + v for y in vs[:k]]
        nws = []
        nvs = []
        best = -1
        i = 0
        j = 0
        n1 = len(ws)
        while i < n1 or j < k:
            if j >= k or (i < n1 and ws[i] < sw[j]):
                cw = ws[i]
                cv = vs[i]
                i += 1
            elif i >= n1 or sw[j] < ws[i]:
                cw = sw[j]
                cv = sv[j]
                j += 1
            else:
                cw = ws[i]
                cv = vs[i] if vs[i] >= sv[j] else sv[j]
                i += 1
                j += 1
            if cv > best:
                best = cv
                nws.append(cw)
                nvs.append(cv)
        ws = nws
        vs = nvs
        if best >= tot_v:
            break
    return vs[-1] if vs else 0


def mitm(items, W):
    n = len(items)
    h = n // 2
    A = items[:h]
    B = items[h:]
    subs_a = [(0, 0)]
    for w, v in A:
        subs_a += [(a + w, b + v) for a, b in subs_a if a + w <= W]
    subs_a.sort(key=lambda p: (p[0], -p[1]))
    aw = []
    av = []
    best = -1
    for a, b in subs_a:
        if b > best:
            best = b
            aw.append(a)
            av.append(b)
    subs_b = [(0, 0)]
    for w, v in B:
        subs_b += [(a + w, b + v) for a, b in subs_b if a + w <= W]
    ans = 0
    for bw, bv in subs_b:
        i = bisect_right(aw, W - bw) - 1
        if i >= 0:
            t = bv + av[i]
            if t > ans:
                ans = t
    return ans


def group_by_weight(items, W):
    items = sorted(items, key=lambda t: (t[0], -t[1]))
    out = []
    i = 0
    n = len(items)
    while i < n:
        w = items[i][0]
        lim = W // w
        j = i
        while j < n and items[j][0] == w and j - i < lim:
            out.append(items[j])
            j += 1
        while j < n and items[j][0] == w:
            j += 1
        i = j
    return out


def solve_case(items, W, tot_v):
    n = len(items)
    if n == 0:
        return 0
    if n <= 30:
        bound = W if W < tot_v else tot_v
        if bound <= 20000:
            return frontier(items, W, tot_v)
        return mitm(items, W)
    if W <= 2000 and n >= 300:
        items = group_by_weight(items, W)
    return frontier(items, W, tot_v)


def solve_batch(data):
    nums = list(map(int, data.split()))
    p = 0
    T = nums[p]
    p += 1
    out = []
    for _ in range(T):
        N = nums[p]
        W = nums[p + 1]
        p += 2
        items = []
        tot_w = 0
        tot_v = 0
        for _ in range(N):
            w = nums[p]
            v = nums[p + 1]
            p += 2
            if w <= W and v > 0:
                items.append((w, v))
                tot_w += w
                tot_v += v
        if tot_w <= W:
            out.append(str(tot_v))
            continue
        if not items:
            out.append('0')
            continue
        out.append(str(solve_case(items, W, tot_v)))
    return ('\n'.join(out) + '\n').encode()
