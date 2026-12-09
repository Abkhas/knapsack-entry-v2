"""Time one solver on one shape in a clean process.

usage: python _timeone.py <solver-module> <shape-name> [reps]

Prints the best CPU milliseconds per solve_batch() call.  Running each solver in
its own process keeps one solver's garbage (and the GC passes it triggers) out of
the other's measurement, which is how the grader runs them.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import shapes


def main():
    mod = __import__(sys.argv[1])
    name = sys.argv[2]
    reps = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    fn = dict((k, f) for k, f, _ in shapes.SHAPES)[name]
    data = shapes.to_bytes(fn())
    fn = lambda: mod.solve_batch(data)
    fn()
    # process_time only ticks every ~15.6 ms here, so accumulate enough reps
    # per round that a single tick is a small fraction of the measured time
    best = None
    for _ in range(reps):
        n = 1
        while True:
            t0 = time.process_time()
            for _ in range(n):
                fn()
            el = time.process_time() - t0
            if el >= 0.35 or n >= 200000:
                break
            n *= 2
        per = el / n
        if best is None or per < best:
            best = per
    print('%.6f' % (best * 1e3))


if __name__ == '__main__':
    main()
