"""Local gate: correctness on every shape + v1 vs v2 timing per shape."""
import os
import random
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import refx
import shapes
import v1_solver
import main as v2


def answers(solver, data):
    return solver.solve_batch(data).split()


TIMER = os.path.join(HERE, '_timeone.py')


def timed_pair(name, runs=5):
    """Median CPU ms per shape, each solver timed in its own fresh process.

    Sharing a process lets one solver's retained garbage (and the GC passes it
    triggers) inflate the other one's CPU time, so the two sides are measured
    separately, the way the grader runs them.  The two sides are interleaved
    run by run: this box's clock speed drifts by up to 2x between runs, and
    timing all of one side first would charge the drift to the other.
    """
    vals = {'v1_solver': [], 'main': []}
    for _ in range(runs):
        for mod in ('v1_solver', 'main'):
            res = subprocess.run([sys.executable, TIMER, mod, name],
                                 capture_output=True, text=True, check=True)
            vals[mod].append(float(res.stdout.strip()))
    out = dict((k, statistics.median(v)) for k, v in vals.items())
    return out['v1_solver'] / 1e3, out['main'] / 1e3


GATE = ('edge16', 'small1500', 'allfit3', 'usable250', 'mixed40',
        'mitm3', 'n150w8000', 'n20000w60', 'mid20', 'val2')


def check_reference(name, cases, got):
    """Cross-check v2 against an independent method where it is affordable."""
    rng = random.Random(99)
    bad = 0
    if name in ('edge16', 'dev_edge9', 'dev_written'):
        for (cap, items), g in zip(cases, got):
            r = refx.brute(items, cap)
            if r != int(g):
                bad += 1
                print('   ! %s brute %s != %s (W=%d n=%d)' % (name, r, g, cap, len(items)))
    elif name == 'small1500':
        for (cap, items), g in zip(cases, got):
            r = refx.best_pairs(items, cap)
            if r != int(g):
                bad += 1
                if bad < 6:
                    print('   ! %s best_pairs %s != %s (W=%d n=%d)' % (name, r, g, cap, len(items)))
    elif name == 'n20000w60':
        for (cap, items), g in zip(cases, got):
            r = refx.capacity_dp(items, cap)
            if r != int(g):
                bad += 1
                print('   ! capacity_dp %s != %s' % (r, g))
    elif name == 'val2':
        for (cap, items), g in zip(cases, got):
            r = refx.value_dp(items, cap)
            if r != int(g):
                bad += 1
                print('   ! value_dp %s != %s' % (r, g))
    elif name in ('mitm3', 'mixed40'):
        for (cap, items), g in zip(cases, got):
            if len(items) <= 18:
                r = refx.brute(items, cap)
            elif len(items) <= 24:
                r = refx.best_pairs(items, cap)
            else:
                continue
            if r != int(g):
                bad += 1
                print('   ! %s ref %s != %s (W=%d n=%d)' % (name, r, g, cap, len(items)))
    elif name in ('mid20', 'dev_practice', 'mixed40'):
        for (cap, items), g in zip(cases, got):
            if len(items) * cap <= 2_000_000:
                r = refx.capacity_dp(items, cap)
                if r != int(g):
                    bad += 1
                    print('   ! capacity_dp %s != %s' % (r, g))
    elif name == 'n150w8000':
        for (cap, items), g in zip(cases, got):
            r = refx.capacity_dp(items, cap)
            if r != int(g):
                bad += 1
                print('   ! capacity_dp %s != %s' % (r, g))
    return bad


def mitm_random_sweep(trials=120):
    """Small MITM-shaped cases (huge weights) against brute force."""
    rng = random.Random(4242)
    bad = 0
    cases = []
    for _ in range(trials):
        n = rng.randint(10, 14)
        items = [(rng.randint(10 ** 11, 10 ** 12), rng.randint(0, 10 ** 9)) for _ in range(n)]
        tw = sum(w for w, _ in items)
        cases.append((int(tw * rng.uniform(0.1, 0.9)), items))
    got = answers(v2, shapes.to_bytes(cases))
    for (cap, items), g in zip(cases, got):
        r = refx.brute(items, cap)
        if r != int(g):
            bad += 1
            if bad < 6:
                print('   ! mitm sweep %s != %s (W=%d n=%d)' % (r, g, cap, len(items)))
    return bad, trials


def main_run(reps=3):
    rows = []
    total_bad = 0
    for name, fn, cap in shapes.SHAPES:
        cases = fn()
        data = shapes.to_bytes(cases)
        a1 = answers(v1_solver, data)
        a2 = answers(v2, data)
        t1, t2 = timed_pair(name)
        same = a1 == a2
        bad = 0 if same else sum(1 for x, y in zip(a1, a2) if x != y)
        bad += check_reference(name, cases, a2)
        total_bad += bad
        ratio = t1 / t2 if t2 else 0.0
        rows.append((name, len(cases), t1, t2, ratio, cap, same))
        print('%-14s T=%-5d v1=%8.1f ms  v2=%8.1f ms  x%5.2f  cap=%.1fs  %s  ref_bad=%d'
              % (name, len(cases), t1 * 1e3, t2 * 1e3, ratio, cap,
                 'MATCH' if same else 'DIFF(%d)' % bad, bad - (0 if same else 0)))
    bad2, trials = mitm_random_sweep()
    total_bad += bad2
    print('mitm_sweep     n=10..14 x%d  brute-force mismatches: %d' % (trials, bad2))
    print()
    print('%-14s %10s %10s %7s %6s %s' % ('shape', 'v1 ms', 'v2 ms', 'ratio', 'cap s', 'panel'))
    allpass = True
    for name, t, t1, t2, ratio, cap, same in rows:
        gate = name in GATE
        ok = same and ratio >= 2.0
        allpass &= (not gate) or ok
        print('%-14s %10.1f %10.1f %7.2f %6.2f %-3s %s'
              % (name, t1 * 1e3, t2 * 1e3, ratio, cap, 'ok' if ok else 'FAIL',
                 'gate' if gate else 'info'))
    print()
    print('all shapes >=2x and exact: %s   (mismatches: %d)' % (allpass, total_bad))
    return allpass


if __name__ == '__main__':
    sys.exit(0 if main_run() else 1)
