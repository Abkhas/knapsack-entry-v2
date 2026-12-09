"""Generators for the hidden-test shapes described in the brief.

Every case is a tuple (W, items) with items a list of (weight, value).
Each case satisfies at least one of the four bounds:
  (1) n*W <= 2e6, (2) n*sum(value) <= 2e6, (3) n <= 30, (4) sum(weight) <= W.
Bounds: T <= 2000, N <= 20000, <= 60000 items/file, 0<=W<=1e18,
1<=weight<=1e12, 0<=value<=1e9.
"""
import random

VMAX = 10 ** 9
WMAX = 10 ** 12
CAPMAX = 10 ** 18


def _rand_items(rng, n, wlo, whi, vlo, vhi):
    return [(rng.randint(wlo, whi), rng.randint(vlo, vhi)) for _ in range(n)]


def shape_edges():
    """16 hand-made edge cases."""
    cs = []
    cs.append((0, [(5, 100)]))                                             # W=0
    cs.append((10, [(10, 7)]))                                             # exactly fits
    cs.append((10, [(11, 7)]))                                             # too heavy
    cs.append((5, [(5, 1), (5, 2), (5, 3)]))                               # equal weights
    cs.append((6, [(3, 10), (3, 10), (3, 10), (3, 10)]))                   # two of four
    cs.append((CAPMAX, _rand_items(random.Random(1), 5, 1, WMAX, 0, VMAX)))  # all fit
    cs.append((CAPMAX, [(1, 0), (2, 0), (3, 0)]))                          # zero values
    cs.append((5, [(2, VMAX), (3, VMAX)]))                                 # two big values
    cs.append((5, [(2, 900), (2, 900), (1, 1000)]))                        # value vs weight
    cs.append((CAPMAX, [(WMAX, VMAX)]))                                    # max weight
    cs.append((20, [(6, 10), (5, 7), (5, 7)]))                             # 10 < 14
    cs.append((7, [(3, 4), (4, 5), (7, 9), (1, 1)]))                       # mixed
    cs.append((30, [(i + 1, (i * 37) % 11) for i in range(20)]))           # small spread
    cs.append((10, [(1, 1)] * 12))                                         # capacity < count
    cs.append((17, [(9, 12), (8, 11), (8, 11), (1, 3)]))                   # equal weights tie
    cs.append((0, [(1, VMAX), (2, VMAX)]))                                 # W=0, nothing fits
    assert len(cs) == 16
    return cs


def shape_small1500():
    """1500 random N 1-12, W 0-60."""
    rng = random.Random(2)
    cs = []
    for _ in range(1500):
        n = rng.randint(1, 12)
        W = rng.randint(0, 60)
        cs.append((W, _rand_items(rng, n, 1, 61, 0, rng.choice([5, 1000, VMAX]))))
    return cs


def shape_allfit3():
    """3 cases of 15,000 items, all-fit variants."""
    rng = random.Random(3)
    cs = []
    for k in range(3):
        items = _rand_items(rng, 15000, 1, WMAX, 0, VMAX)
        tw = sum(w for w, _ in items)
        if k == 0:
            W = tw
        elif k == 1:
            W = tw + 1
        else:
            W = CAPMAX
        cs.append((W, items))
    return cs


def shape_usable250():
    """1 case N=20000 W=4000 with only 250 usable."""
    rng = random.Random(4)
    W = 4000
    items = _rand_items(rng, 250, 1, W, 0, VMAX)
    items += _rand_items(rng, 19750, W + 1, WMAX, 0, VMAX)
    rng.shuffle(items)
    return [(W, items)]


def shape_mixed40():
    """40 mixed cases, one per regime flavour."""
    rng = random.Random(5)
    cs = []
    for _ in range(10):                                    # capacity regime
        n = rng.randint(40, 400)
        W = rng.randint(200, 5000)
        cs.append((W, _rand_items(rng, n, 1, W + 200, 0, VMAX)))
    for _ in range(10):                                    # value regime
        n = rng.randint(40, 300)
        vhi = rng.randint(3, 30)
        items = _rand_items(rng, n, 10 ** 9, WMAX, 1, vhi)
        tw = sum(w for w, _ in items)
        cs.append((max(1, int(tw * rng.choice([0.2, 0.3, 0.5]))), items))
    for _ in range(5):                                     # MITM
        n = rng.randint(20, 30)
        items = _rand_items(rng, n, 10 ** 11, WMAX, 0, VMAX)
        tw = sum(w for w, _ in items)
        cs.append((max(1, int(tw * rng.choice([0.25, 0.4, 0.6]))), items))
    for _ in range(5):                                     # all fit
        n = rng.randint(5, 500)
        items = _rand_items(rng, n, 1, WMAX, 0, VMAX)
        cs.append((sum(w for w, _ in items), items))
    for _ in range(10):                                    # edges
        n = rng.randint(1, 15)
        W = rng.choice([0, 1, 2, 3, 7, 60, 1000, CAPMAX])
        cs.append((W, _rand_items(rng, n, 1, max(1, min(WMAX, W + 5)), 0, VMAX)))
    return cs


def shape_mitm3():
    """3 MITM cases N=26/28/30, weights 1e11..1e12."""
    rng = random.Random(6)
    cs = []
    for n in (26, 28, 30):
        items = _rand_items(rng, n, 10 ** 11, WMAX, 0, VMAX)
        tw = sum(w for w, _ in items)
        cs.append((int(tw * 0.45), items))
    return cs


def shape_n150w8000():
    """1 case N=150 W=8000, value ~ weight + 800 (near-linear cloud)."""
    rng = random.Random(7)
    items = []
    for _ in range(150):
        w = rng.randint(1, 3000)
        items.append((w, max(0, min(VMAX, w + 800 + rng.randint(-300, 300)))))
    return [(8000, items)]


def shape_n20000w60():
    """1 case N=20000 W=60."""
    rng = random.Random(8)
    return [(60, _rand_items(rng, 20000, 1, 60, 0, VMAX))]


def shape_mid20():
    """20 cases N 80-120, W 500-800 (also the dev practice test)."""
    rng = random.Random(9)
    cs = []
    for _ in range(20):
        n = rng.randint(80, 120)
        W = rng.randint(500, 800)
        cs.append((W, _rand_items(rng, n, 1, W + 50, 0, VMAX)))
    return cs


def shape_val2():
    """2 cases N=500, values 1-4, weights 1e9-1e12, W = 30% of total weight."""
    rng = random.Random(10)
    cs = []
    for _ in range(2):
        items = _rand_items(rng, 500, 10 ** 9, WMAX, 1, 4)
        tw = sum(w for w, _ in items)
        cs.append((int(tw * 0.3), items))
    return cs


def shape_written_examples():
    """Two small written examples, in the style of the public samples."""
    cs = [
        (10, [(2, 3), (3, 4), (4, 5), (5, 6)]),
        (50, [(10, 60), (20, 100), (30, 120)]),
    ]
    return cs


SHAPES = [
    ("edge16", shape_edges, 1.0),
    ("small1500", shape_small1500, 1.5),
    ("allfit3", shape_allfit3, 1.5),
    ("usable250", shape_usable250, 1.5),
    ("mixed40", shape_mixed40, 1.5),
    ("mitm3", shape_mitm3, 1.6),
    ("n150w8000", shape_n150w8000, 1.6),
    ("n20000w60", shape_n20000w60, 1.6),
    ("mid20", shape_mid20, 1.6),
    ("val2", shape_val2, 1.6),
    ("dev_written", shape_written_examples, 1.0),
    ("dev_edge9", lambda: shape_edges()[:9], 1.0),
    ("dev_practice", shape_mid20, 1.6),
]


def to_bytes(cases):
    lines = [str(len(cases))]
    for W, items in cases:
        lines.append("%d %d" % (len(items), W))
        lines.extend("%d %d" % (w, v) for w, v in items)
    return ("\n".join(lines) + "\n").encode()


if __name__ == "__main__":
    for name, fn, cap in SHAPES:
        cases = fn()
        n_items = sum(len(it) for _, it in cases)
        print("%-14s T=%-5d items=%-6d cap=%.1fs" % (name, len(cases), n_items, cap))
