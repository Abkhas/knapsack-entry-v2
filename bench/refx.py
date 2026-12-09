"""Independent references for correctness checks.

best_pairs: dictionary of best value per reachable weight (a different data
structure from both v1's sorted frontier and v2's packed rows).
brute: plain recursive subset enumeration.
value_dp: min-weight-per-value DP, written independently from main.py.
"""


def best_pairs(items, cap):
    m = {0: 0}
    for w, v in items:
        for cw, cv in list(m.items()):
            nw = cw + w
            if nw <= cap:
                nv = cv + v
                if nv > m.get(nw, -1):
                    m[nw] = nv
    return max(m.values())


def brute(items, cap):
    items = [(w, v) for w, v in items if w <= cap and v > 0]
    best = 0

    def rec(i, w, v):
        nonlocal best
        if v > best:
            best = v
        if i == len(items):
            return
        for j in range(i, len(items)):
            wj, vj = items[j]
            if w + wj <= cap:
                rec(j + 1, w + wj, v + vj)

    rec(0, 0, 0)
    return best


def value_dp(items, cap):
    tot = sum(v for _, v in items)
    inf = float('inf')
    f = [inf] * (tot + 1)
    f[0] = 0
    for w, v in items:
        for j in range(tot, v - 1, -1):
            t = f[j - v] + w
            if t < f[j]:
                f[j] = t
    for j in range(tot, -1, -1):
        if f[j] <= cap:
            return j
    return 0


def capacity_dp(items, cap):
    dp = [0] * (cap + 1)
    for w, v in items:
        for c in range(cap, w - 1, -1):
            t = dp[c - w] + v
            if t > dp[c]:
                dp[c] = t
    return dp[cap]
