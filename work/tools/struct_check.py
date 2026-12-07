import json, os, subprocess, array, math, sys
ROOT = os.path.expanduser('~/work/repo')
os.environ['SPANROOT'] = ROOT
sys.path.insert(0, os.path.join(ROOT, 'work', 'tools'))
import grade_wf as G
ref = G.load_ref(os.path.join(ROOT, 'work', 'tools', 'quran-uthmani.txt'))
SR = 16000
THR = 0.01  # ~ -40 dBFS

def tail_stats(path):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-sseof', '-0.5', '-i', path,
                        '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                       capture_output=True)
    a = array.array('h'); a.frombytes(p.stdout[:len(p.stdout)//2*2])
    n = len(a)
    if n == 0:
        return None
    lastv = -1
    for i in range(n - 1, -1, -1):
        if abs(a[i]) > int(THR * 32767):
            lastv = i; break
    trail = (n - 1 - lastv) / SR if lastv >= 0 else n / SR
    def pk(lo, hi):
        lo = max(0, lo); hi = min(n, hi)
        if hi <= lo: return -120.0
        m = max(abs(x) for x in a[lo:hi]) / 32767.0
        return round(20 * math.log10(m), 1) if m > 0 else -120.0
    return {'decoded_s': round(n / SR, 3),
            'trailing_silence_s': round(trail, 3),
            'tail_peak_dbfs_50ms': pk(n - int(0.05 * SR), n),
            'pre_peak_dbfs_200ms': pk(n - int(0.25 * SR), n - int(0.05 * SR))}

def main(tables, mp3dir, out):
    files = []
    for t in tables:
        d = json.load(open(os.path.join(ROOT, 'work', t), encoding='utf-8'))
        for i, r in enumerate(d['files']):
            nxt = d['files'][i + 1] if i + 1 < len(d['files']) else None
            files.append({'file': r['file'], 'end_s': r.get('end_s'), 'dur_s': r.get('dur_s'),
                          'next': nxt['file'] if nxt else None,
                          'next_start_s': nxt.get('start_s') if nxt else None})
    rows = []
    for f in files:
        st = tail_stats(os.path.join(mp3dir, f['file'] + '.mp3')) or {}
        seam = None
        if f['next'] and f['end_s'] is not None and f['next_start_s'] is not None:
            seam = round(f['next_start_s'] - f['end_s'], 4)
        # next-file opening from an existing whole-file read, if there is one
        head_ok = None; head_heard = None; head_exp = None
        if f['next']:
            toks = G.read_tokens(f['next'], ed='128')
            exp = G.expected(f['next'], ref)
            if toks and exp and f['next'] not in G.MUSKIL:
                head_heard, head_exp = toks[0], exp[0]
                head_ok = G.cls_edge(toks[0], exp[0], first=True).startswith(G.PASS_PREFIX)
        row = dict(f, seam_s=seam, next_opens_own_word=head_ok,
                   next_first_heard=head_heard, next_first_expected=head_exp, **st)
        row['quiet_at_boundary'] = (st.get('trailing_silence_s') or 0) >= 0.05
        row['voiced_within_50ms'] = (st.get('tail_peak_dbfs_50ms') or -120) > -40.0
        rows.append(row)
    json.dump({'tables': tables, 'mp3dir': mp3dir, 'rows': rows}, open(out, 'w'), ensure_ascii=False, indent=1)
    bad_quiet = [r['file'] for r in rows if not r['quiet_at_boundary']]
    bad_voiced = [r['file'] for r in rows if r['voiced_within_50ms']]
    bad_seam = [r['file'] for r in rows if r['seam_s'] is not None and abs(r['seam_s']) > 0.002]
    bad_head = [r['file'] for r in rows if r['next_opens_own_word'] is False]
    unknown_head = [r['file'] for r in rows if r['next_opens_own_word'] is None]
    print('rows', len(rows))
    print('not quiet at boundary (<50 ms tail silence):', len(bad_quiet), bad_quiet[:12])
    print('voiced within 50 ms of last sample:', len(bad_voiced), bad_voiced[:12])
    print('seam not zero (>2 ms):', len(bad_seam), bad_seam[:12])
    print('next file does NOT open on its own first word:', len(bad_head), bad_head[:12])
    print('next-file head unread/unknown:', len(unknown_head), unknown_head[:12])
    ts = sorted(r['trailing_silence_s'] for r in rows if r.get('trailing_silence_s') is not None)
    if ts:
        print('trailing silence s: min %.2f  median %.2f  max %.2f' % (ts[0], ts[len(ts)//2], ts[-1]))
    print('rows with trailing silence >= 0.29 s:', sum(1 for x in ts if x >= 0.29), 'of', len(ts))

if __name__ == '__main__':
    main(sys.argv[1].split(','), sys.argv[2], sys.argv[3])
