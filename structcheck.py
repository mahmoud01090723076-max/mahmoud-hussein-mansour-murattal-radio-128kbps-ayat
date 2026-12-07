"""structcheck.py - the owner's four structural checks, from the envelope only, no transcription.

For every delivered file of the slice, on the 128 kbps edition (the 64 kbps edition is the same cut):
  head_quiet_s     quiet run at the head, before the first voiced frame (20 ms frames, >0.02 = voiced)
  voiced_at_start  a voiced frame inside the first 50 ms - the cut would sit inside a sound
  tail_quiet_s     quiet run at the tail, after the last voiced frame
  voiced_at_end    a voiced frame inside the last 50 ms
and from the span table:
  seam_zero        the next file starts exactly where this one ends (overlap and gap both 0)
"""
import json, os, subprocess, sys
import numpy as np
SR = 16000; HOP = 320; WIN = 800; TH = 0.02
ROOT = os.environ.get('SPANROOT', '/tmp/wS2')

def env(path):
    raw = subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar',str(SR),'-f','s16le','-'],
                         capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    n = max(0, (len(a) - WIN) // HOP)
    rms = np.array([np.sqrt((a[i*HOP:i*HOP+WIN]**2).mean()) for i in range(n)])
    return rms, len(a) / SR

out = {}
for s in sys.argv[1:]:
    sp = json.load(open(os.path.join(ROOT, 'work', 'spans_%s.json' % s), encoding='utf-8'))
    rows = sp['files']
    per = {}
    for r in rows:
        p = os.path.join(ROOT, 'repo128', r['file'] + '.mp3')
        rms, dur = env(p)
        v = np.where(rms > TH)[0]
        if len(v) == 0:
            per[r['file']] = {'dur_s': round(dur,3), 'head_quiet_s': None, 'voiced_at_start': None,
                              'tail_quiet_s': None, 'voiced_at_end': None, 'note': 'no voiced frame above 0.02'}
            continue
        head = v[0] * HOP / SR
        tail = dur - (v[-1] * HOP + WIN) / SR
        per[r['file']] = {'dur_s': round(dur,3),
                          'head_quiet_s': round(head, 3),
                          'voiced_at_start': bool(v[0] * HOP < 0.05 * SR),
                          'tail_quiet_s': round(tail, 3),
                          'voiced_at_end': bool(dur - (v[-1]*HOP + WIN)/SR < 0.05)}
    # seam closure from the span table
    seams = []
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i+1]
        gap = round(b['start_s'] - a['end_s'], 3)
        seams.append({'seam': '%s|%s' % (a['file'], b['file']), 'gap_s': gap,
                      'overlap_samples': b.get('overlap_samples'), 'zero': abs(gap) < 0.0005})
    out[s] = {'files': len(rows), 'per_file': per, 'seams': seams,
              'seams_zero': sum(1 for x in seams if x['zero']), 'seams_total': len(seams),
              'voiced_at_start': [k for k, x in per.items() if x.get('voiced_at_start')],
              'voiced_at_end': [k for k, x in per.items() if x.get('voiced_at_end')],
              'head_min_s': min([x['head_quiet_s'] for x in per.values() if x['head_quiet_s'] is not None] or [None]),
              'tail_min_s': min([x['tail_quiet_s'] for x in per.values() if x['tail_quiet_s'] is not None] or [None])}
    print(s, 'files', len(rows), 'seams zero %d/%d' % (out[s]['seams_zero'], out[s]['seams_total']),
          'voiced at start', out[s]['voiced_at_start'], 'voiced at end', out[s]['voiced_at_end'],
          'head min', out[s]['head_min_s'], 'tail min', out[s]['tail_min_s'], flush=True)
json.dump(out, open(os.path.join(ROOT, 'work', 'structcheck_010_016.json'), 'w'), ensure_ascii=False, indent=1)
print('written')
