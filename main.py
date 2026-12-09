import os
from bisect import bisect_right

# Exact 0/1 knapsack, per-case dispatch on the four guaranteed bounds.
#   (4) every usable item fits     -> sum of values
#   (3) n <= 30 and no cheap bound -> meet in the middle (Pareto halves)
#   (1) n*W small, (2) n*sum(v) small -> packed SWAR DP over the cheaper
#       of capacities / values: the DP row lives in one big int, one
#       fixed-width field per cell, whole rows updated with a handful of
#       C-level shifts/adds/comparisons.
# Reads /input/<id>.in, writes /output/<id>.out.

IN_DIR = '/input'
OUT_DIR = '/output'

DP_SWITCH = 300_000          # n*bound above which MITM wins for n <= 30
GROUP_MIN_N = 400            # item count above which duplicate weights fold
_CONST = {}                  # (field bits, cells) -> packed row constants


def reduce_by_weight(items, cap):
    """Keep only the top cap//w values of each weight w.

    At most cap//w items of weight w can ever be used, so a dropped item can
    always be swapped for a kept one of the same weight and >= value.
    """
    buckets = {}
    get = buckets.get
    for w, v in items:
        b = get(w)
        if b is None:
            buckets[w] = [v]
        else:
            b.append(v)
    out = []
    for w, vals in buckets.items():
        lim = cap // w
        if len(vals) > lim:
            vals = sorted(vals, reverse=True)[:lim]
        out.extend([(w, v) for v in vals])
    return out


def dp_capacity(items, cap):
    dp = [0] * (cap + 1)
    for w, v in items:
        for c in range(cap, w - 1, -1):
            t = dp[c - w] + v
            if t > dp[c]:
                dp[c] = t
    return dp[cap]


def dp_value(items, tot_v, cap):
    """Min weight reaching each exact value; answer = largest feasible value."""
    inf = 1 << 62
    f = [inf] * (tot_v + 1)
    f[0] = 0
    reach = 0
    for w, v in items:
        hi = reach + v
        if hi > tot_v:
            hi = tot_v
        for j in range(hi, v - 1, -1):
            t = f[j - v] + w
            if t < f[j]:
                f[j] = t
        reach = hi
    for j in range(tot_v, -1, -1):
        if f[j] <= cap:
            return j
    return 0


def _ratio(item):
    return item[1] / item[0]


def lagrange_reduce(items, cap):
    """One exact Lagrangian fixing round.

    With lambda = p/q the fractional upper bound is
        OPT <= UB = (p*cap + sum(max(0, v*q - p*w))) / q,
    valid for any lambda >= 0.  Given any feasible value LB, an item with
    reduced cost v*q - p*w > q*UB - q*LB cannot be left out of an optimal
    solution, and one with v*q - p*w < -(q*UB - q*LB) must be left out; all
    other items form the core.  Returns (value fixed IN, weight fixed IN,
    core items, capacity left), so the answer is value_in + OPT(core, left).

    Ordering the items by ratio and taking lambda from the first item that
    does not fit makes every earlier reduced cost non-negative, which turns
    the upper bound into q*(lb + p*(cap - fitted_weight)/q) and leaves
    gap = p * (capacity that the greedy prefix did not use).  The caller's
    list is sorted in place; its order carries no meaning.
    """
    items.sort(key=_ratio, reverse=True)
    rem = cap
    lb = 0
    p = q = 0
    for w, v in items:
        if w <= rem:
            rem -= w
            lb += v
        else:
            p = v
            q = w
            break
    if q == 0:
        return lb, 0, [], 0
    gap = p * rem
    vin = 0
    win = 0
    core = []
    push = core.append
    for w, v in items:
        if w > cap:
            continue
        a = v * q - p * w
        if a > gap:
            vin += v
            win += w
        elif a >= -gap:
            push((w, v))
    left = cap - win
    if win:
        # fixed items ate capacity: a core item may no longer fit at all
        core = [t for t in core if t[0] <= left]
    return vin, win, core, left


def tiny(items, cap):
    """Exact answer for a handful of items by enumerating their subsets.

    Cheaper than building a DP row when n <= 4: 15 combinations at most,
    all on small ints, no big-int machinery.
    """
    n = len(items)
    if n == 1:
        w0, v0 = items[0]
        return v0 if w0 <= cap else 0
    if n == 2:
        (w0, v0), (w1, v1) = items
        best = v0 if v0 > v1 else v1
        if w0 + w1 <= cap and v0 + v1 > best:
            best = v0 + v1
        return best
    if n == 3:
        (w0, v0), (w1, v1), (w2, v2) = items
        best = v0
        if v1 > best:
            best = v1
        if v2 > best:
            best = v2
        t = v0 + v1
        if w0 + w1 <= cap and t > best:
            best = t
        t = v0 + v2
        if w0 + w2 <= cap and t > best:
            best = t
        t = v1 + v2
        if w1 + w2 <= cap and t > best:
            best = t
        t = v0 + v1 + v2
        if w0 + w1 + w2 <= cap and t > best:
            best = t
        return best
    (w0, v0), (w1, v1), (w2, v2), (w3, v3) = items
    best = v0
    for v in (v1, v2, v3):
        if v > best:
            best = v
    w01 = w0 + w1
    v01 = v0 + v1
    if w01 <= cap and v01 > best:
        best = v01
    w02 = w0 + w2
    v02 = v0 + v2
    if w02 <= cap and v02 > best:
        best = v02
    w03 = w0 + w3
    v03 = v0 + v3
    if w03 <= cap and v03 > best:
        best = v03
    w12 = w1 + w2
    v12 = v1 + v2
    if w12 <= cap and v12 > best:
        best = v12
    w13 = w1 + w3
    v13 = v1 + v3
    if w13 <= cap and v13 > best:
        best = v13
    w23 = w2 + w3
    v23 = v2 + v3
    if w23 <= cap and v23 > best:
        best = v23
    t = v01 + v2
    if w01 + w2 <= cap and t > best:
        best = t
    t = v01 + v3
    if w01 + w3 <= cap and t > best:
        best = t
    t = v02 + v3
    if w02 + w3 <= cap and t > best:
        best = t
    t = v12 + v3
    if w12 + w3 <= cap and t > best:
        best = t
    t = v01 + v23
    if w01 + w23 <= cap and t > best:
        best = t
    return best


def _swar_setup(fbits, cells):
    """Cached row constants: unit-per-field vector, field mask, guard mask."""
    if cells > 4096:
        nbyte = fbits // 8
        ones = int.from_bytes((b'\x01' + b'\x00' * (nbyte - 1)) * cells, 'little')
        return ones, (1 << fbits) - 1, ones << (fbits - 1)
    key = (fbits, cells)
    got = _CONST.get(key)
    if got is None:
        nbyte = fbits // 8
        ones = int.from_bytes((b'\x01' + b'\x00' * (nbyte - 1)) * cells, 'little')
        got = (ones, (1 << fbits) - 1, ones << (fbits - 1))
        if len(_CONST) < 512:
            _CONST[key] = got
    return got


def packed_capacity(items, cap, tot_v):
    """SWAR max-plus row DP: dp[c] = best value within capacity c."""
    need = (2 * tot_v).bit_length() + 2
    fbits = (need + 7) // 8 * 8
    cells = cap + 1
    ones, fld, guard = _swar_setup(fbits, cells)
    full = (1 << (fbits * cells)) - 1
    sh = fbits - 1
    masks = {}
    dp = 0
    for w, v in items:
        lim = masks.get(w)
        if lim is None:
            lim = full ^ ((1 << (w * fbits)) - 1)
            masks[w] = lim
        cand = ((dp << (w * fbits)) + v * ones) & lim
        t = ((dp | guard) - cand) & guard
        msk = t - (t >> sh)
        dp = cand ^ ((dp ^ cand) & msk)
    return (dp >> (cap * fbits)) & fld


def packed_value(items, tot_v, cap, tot_w):
    """SWAR min-weight row DP over values; answer = largest feasible value."""
    need = (tot_w if tot_w > cap else cap).bit_length() + 3
    fbits = (need + 7) // 8 * 8
    cells = tot_v + 1
    ones, fld, guard = _swar_setup(fbits, cells)
    full = (1 << (fbits * cells)) - 1
    sh = fbits - 1
    inf = 1 << (fbits - 2)
    f = inf * ones
    f ^= inf
    masks = {}
    for w, v in items:
        pat = masks.get(v)
        if pat is None:
            pat = inf * (ones & ((1 << (v * fbits)) - 1))
            masks[v] = pat
        cand = (((f << (v * fbits)) + w * ones) & full) | pat
        t = ((f | guard) - cand) & guard
        msk = t - (t >> sh)
        f = f ^ ((f ^ cand) & msk)
    t = ((cap * ones | guard) - f) & guard
    if not t:
        return 0
    return (t.bit_length() - 1) // fbits

def mitm(items, cap):
    n = len(items)
    h = n >> 1
    half = items[:h]
    rest = items[h:]
    subs = [(0, 0)]
    for w, v in half:
        subs += [(a + w, b + v) for a, b in subs if a + w <= cap]
    subs.sort()
    aw = []
    av = []
    best = -1
    for a, b in subs:
        if b > best:
            best = b
            aw.append(a)
            av.append(b)
    subs = [(0, 0)]
    for w, v in rest:
        subs += [(a + w, b + v) for a, b in subs if a + w <= cap]
    subs.sort()
    ans = 0
    for bw, bv in subs:
        i = bisect_right(aw, cap - bw) - 1
        if i >= 0:
            t = bv + av[i]
            if t > ans:
                ans = t
    return ans


def dispatch(items, cap, tot_v, tot_w):
    n = len(items)
    wc = n * cap
    vc = n * tot_v
    if n <= 30 and wc > DP_SWITCH and vc > DP_SWITCH:
        return mitm(items, cap)
    if wc <= vc:
        return packed_capacity(items, cap, tot_v)
    return packed_value(items, tot_v, cap, tot_w)


def solve_case(items, cap, tot_v, tot_w):
    n = len(items)
    if n <= 4:
        return tiny(items, cap)
    if n > GROUP_MIN_N:
        items = reduce_by_weight(items, cap)
        tot_w = 0
        tot_v = 0
        for w, v in items:
            tot_w += w
            tot_v += v
        n = len(items)
        if n <= 4:
            return tiny(items, cap)
    base = 0
    for _ in range(4):
        vin, win, core, cap = lagrange_reduce(items, cap)
        base += vin
        k = len(core)
        if k == 0:
            return base
        tot_v -= vin
        tot_w -= win
        if tot_v <= 0:
            return base
        items = core
        if k <= 4:
            return base + tiny(items, cap)
        if tot_w <= cap:
            return base + tot_v
        shrink = k * 4 <= n * 3
        n = k
        if not shrink:
            break
    return base + dispatch(items, cap, tot_v, tot_w)


def solve_batch(data):
    toks = data.split()
    t = int(toks[0])
    # Files whose cases average a few hundred items are converted in one pass;
    # files of big cases are read token by token so an all-fit case never
    # converts its values (the weight total settles it).
    nums = None if len(toks) > 512 * t else list(map(int, toks))
    p = 1
    out = []
    for _ in range(t):
        if nums is None:
            n = int(toks[p])
            cap = int(toks[p + 1])
            p += 2
            q = p + 2 * n
            if 256 <= n <= cap:
                tot_w = sum(map(int, toks[p:q:2]))
                if tot_w <= cap:
                    out.append(str(sum(map(int, toks[p + 1:q:2]))))
                    p = q
                    continue
            ws = list(map(int, toks[p:q:2]))
            vs = list(map(int, toks[p + 1:q:2]))
            tot_w = sum(ws)
            p = q
        else:
            n = nums[p]
            cap = nums[p + 1]
            p += 2
            q = p + 2 * n
            ws = nums[p:q:2]
            tot_w = sum(ws)
            if tot_w <= cap:
                # every item fits: the answer is the value of all of them
                out.append(str(sum(nums[p + 1:q:2])))
                p = q
                continue
            vs = nums[p + 1:q:2]
            p = q
        if tot_w <= cap:
            out.append(str(sum(vs)))
            continue
        if max(ws) <= cap:
            # every item is individually feasible: no filtering by weight
            items = list(zip(ws, vs))
            if n <= 64 and 0 in vs:
                # zero-value items only bloat the core on small cases
                items = [(w, v) for w, v in items if v]
                tot_w = 0
                tot_v = 0
                for w, v in items:
                    tot_w += w
                    tot_v += v
            else:
                # totals are already known: sum the values, keep the weight total
                tot_v = sum(vs)
        else:
            items = [(w, v) for w, v in zip(ws, vs) if w <= cap and v > 0]
            tot_w = 0
            tot_v = 0
            for w, v in items:
                tot_w += w
                tot_v += v
        if not items:
            out.append('0')
            continue
        if tot_w <= cap:
            out.append(str(tot_v))
            continue
        if len(items) <= 4:
            out.append(str(tiny(items, cap)))
            continue
        out.append(str(solve_case(items, cap, tot_v, tot_w)))
    return ('\n'.join(out) + '\n').encode()


def main():
    name = None
    for fn in os.listdir(IN_DIR):
        if fn.endswith('.in'):
            name = fn
            break
    if name is None:
        raise SystemExit('no .in file in ' + IN_DIR)
    with open(IN_DIR + '/' + name, 'rb') as f:
        data = f.read()
    res = solve_batch(data)
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_DIR + '/' + name[:-3] + '.out', 'wb') as f:
        f.write(res)


if __name__ == '__main__':
    main()
