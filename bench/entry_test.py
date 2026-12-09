"""End-to-end check of the entry: file I/O only, run twice, compare outputs."""
import filecmp
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import main
import refx
import shapes

IN = os.path.join(HERE, '.tmp_in')
OUT = os.path.join(HERE, '.tmp_out')
shutil.rmtree(IN, ignore_errors=True)
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(IN)

cases = []
for name in ('edge16', 'small1500'):
    cases.extend(dict((k, f) for k, f, _ in shapes.SHAPES)[name]())
data = shapes.to_bytes(cases)
with open(os.path.join(IN, 'sample.in'), 'wb') as f:
    f.write(data)

main.IN_DIR = IN
main.OUT_DIR = OUT
main.main()
shutil.copy(os.path.join(OUT, 'sample.out'), os.path.join(HERE, 'run1.tmp'))
main.main()

same = filecmp.cmp(os.path.join(HERE, 'run1.tmp'), os.path.join(OUT, 'sample.out'),
                   shallow=False)
with open(os.path.join(OUT, 'sample.out'), 'rb') as f:
    got = f.read().split()
want = [str(refx.brute(items, cap)).encode() if len(items) <= 16 else None
        for cap, items in cases]
bad = 0
for i, ((cap, items), g) in enumerate(zip(cases, got)):
    if len(items) > 16:
        w = int(str(refx.best_pairs(items, cap)).encode())
    else:
        w = int(want[i])
    if int(g) != w:
        bad += 1
        print('  ! case %d got %s want %s (W=%d n=%d)' % (i, g, w, cap, len(items)))
print('lines=%d expected=%d  second run identical=%s  wrong=%d'
      % (len(got), len(cases), same, bad))
os.remove(os.path.join(HERE, 'run1.tmp'))
shutil.rmtree(IN, ignore_errors=True)
shutil.rmtree(OUT, ignore_errors=True)
sys.exit(0 if same and bad == 0 and len(got) == len(cases) else 1)
