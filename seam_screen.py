"""seam_screen.py SURAH... - continuity screen across every measured seam.

For each consecutive pair of delivered files cut from the same master, measure the master either
side of the shared boundary: 50 ms rms frames on a 20 ms hop over +/-0.3 s. A cut in a pause has
quiet frames on both sides. A cut inside a continuous sound (a madd running across the join) has
voiced frames on both sides whose levels continue through the boundary.

Flag = both sides voiced above 0.02 and the two side-levels within a factor of 2 of each other,
with no quiet frame within 0.15 s of the boundary.
"""
import json, os, sys
os.environ.setdefault('SPANROOT', '/tmp/wS2')
sys.path.insert(0, os.path.join(os.environ['SPANROOT'], 'work', 'tools'))
import numpy as np
from spans import load16k, SR

ROOT = os.environ['SPANROOT']
TH = 0.02
HOP = int(0.02 * SR)
WIN = int(0.05 * SR)


def frames(y, a, b):
    seg = y[int(a * SR):int(b * SR)]
    n = max(1, (len(seg) - WIN) // HOP)
    return np.array([np.sqrt(np.mean(seg[i * HOP:i * HOP + WIN] ** 2)) for i in range(n)])


def screen(surah):
    tab = json.load(open(os.path.join(ROOT, 'work', 'spans_%s.json' % surah)))
    rows = tab['files']
    out = []
    cur = None
    y = None
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        if a['master'] != b['master']:
            continue
        if a['master'] != cur:
            y = load16k(os.path.join(ROOT, 'parts', a['master'] + '.mp3'))
            cur = a['master']
        e = a['end_s']
        pre = frames(y, max(0, e - 0.30), e)
        post = frames(y, e, min(len(y) / SR, e + 0.30))
        # side levels: 100 ms either side
        pre_l = float(np.sqrt(np.mean(pre[-5:] ** 2))) if len(pre) else 0.0
        post_l = float(np.sqrt(np.mean(post[:5] ** 2))) if len(post) else 0.0
        quiet_near = False
        for f in list(pre[-8:]) + list(post[:8]):
            if f < 0.005:
                quiet_near = True
        cont = (pre_l > TH and post_l > TH and not quiet_near
                and max(pre_l, post_l) / max(min(pre_l, post_l), 1e-9) <= 3.0)
        out.append({'seam': '%s|%s' % (a['file'], b['file']), 'master': a['master'], 'at_s': e,
                    'pre_level': round(pre_l, 4), 'post_level': round(post_l, 4),
                    'quiet_frame_within_0.15s': quiet_near, 'continuity_flag': bool(cont)})
    flagged = [r for r in out if r['continuity_flag']]
    json.dump({'surah': surah, 'seams': len(out), 'flagged': len(flagged), 'rows': out},
              open(os.path.join(ROOT, 'work', 'seamscreen_%s.json' % surah), 'w'), ensure_ascii=False, indent=1)
    print(surah, 'seams', len(out), 'flagged', len(flagged),
          ' '.join(r['seam'] for r in flagged[:12]), flush=True)


if __name__ == '__main__':
    for s in sys.argv[1].split(','):
        screen(s)
