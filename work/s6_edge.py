"""S6 edge record builder. Reads the tree's own outputs and adds nothing but derived fields.
Per row: first_heard, last_heard, first_expected, last_expected, n, expected, diff, verdict,
instrument, transcript, surplus fields, and the envelope's last voiced time."""
import json, os, re, sys, subprocess
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import grade_wf as G
ROOT = os.environ.get('SPANROOT', os.path.expanduser('~/s6'))
SR = 16000
MUSKIL_SURAHS = {41, 42, 43, 44, 45, 46}   # حم
MUSKIL_ONE = {50}                          # ق

# rows settled by a windowed read or by an owner ruling, not by the whole-file grade
WINDOW = {
 '044015': "cleared on a tail window 4.8-10.8 s: hears the ayah's last word عائدون as a mangled token",
 '044035': "head repetition of the previous ayah's last word ليقولون at 0.00-1.28 s, kept by the owner's ruling 71498794: the reciter repeating, not a defect",
 '046023': "cleared on a head window 0-3.5 s: hears قال+إنما as one fused token (opening-word fusion)",
 '049007': "cleared on a head window 0-4.0 s: hears واعلموا as ولموا, plus a repetition loop inside the read",
 '045035': "cleared under the dagger-alef fold: reference ذَٰلِكُم reads ذالكم under norm() but ذلكم under norm_nodag, and the reader says ذلك",
 '049006': "شكراً لكم at 29.86-30.54 s cleared on the three conditions: the phrase sits after the last real speech (29.94 s), the ayah's last word نادمين is present at 28.32-29.86 s, and last speech 29.94 s in a 30.573 s file is consistent with the ayah",
}

def env(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                       capture_output=True)
    y = np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)
    hop = int(0.02 * SR)
    n = len(y) // hop
    e = np.array([np.sqrt(np.mean(y[i*hop:(i+1)*hop]**2)) for i in range(n)]) if n else np.array([])
    thr = 0.01
    voiced = np.where(e > thr)[0]
    last = round(float((voiced[-1] + 1) * hop / SR), 3) if len(voiced) else 0.0
    tail = round(len(y)/SR - last, 3)
    peak = round(float(np.max(np.abs(y))), 4) if len(y) else 0.0
    return {'file_s': round(len(y)/SR, 3), 'last_voiced_s': last, 'tail_silence_s': tail, 'peak': peak,
            'rms_tail': round(float(np.sqrt(np.mean(y[voiced[-1]*hop:]**2))) if len(voiced) else 0.0, 6)}

def main():
    s3 = sys.argv[1].zfill(3)
    ref = G.load_ref()
    d = json.load(open(os.path.join(ROOT, 'work', 'spans_%s.json' % s3), encoding='utf-8'))
    out = []
    for r in d['files']:
        name = r['file']
        exp = G.expected(name, ref)
        rp = os.path.join(ROOT, 'work', 'mainread_std', '128', name + '.json')
        if not os.path.exists(rp):
            out.append({'file': name, 'status': 'no read'}); continue
        wj = json.load(open(rp, encoding='utf-8'))
        toks = [x for x in (wj['words'] if isinstance(wj, dict) else wj) if G.norm(x.get('w') or '')]
        inst = wj.get('instrument') if isinstance(wj, dict) else None
        rec = {'file': name, 'n': len(toks), 'expected': len(exp) if exp else None,
               'transcript': [(x['w'], x['s'], x['e']) for x in toks],
               'instrument': inst, 'dur_s': r['dur_s'], 'cc_128k': r['cc_128k'],
               'surplus_count': r.get('surplus_count'), 'surplus_tokens': r.get('surplus_tokens'),
               'reached_last_word': r.get('reached_last_word'),
               'silence_after_speech_s': r.get('silence_after_speech_s')}
        if not toks or not exp:
            rec['verdict'] = 'no read' if not toks else 'no reference'
            out.append(rec); continue
        rec['first_heard'] = toks[0]['w'].strip(); rec['last_heard'] = toks[-1]['w'].strip()
        rec['first_expected'] = exp[0]; rec['last_expected'] = exp[-1]
        rec['diff'] = len(toks) - len(exp)
        s_, a_ = int(name[:3]), int(name[3:])
        musk = (a_ == 1 and (s_ in MUSKIL_SURAHS or s_ in MUSKIL_ONE))
        if name in G.MUSKIL:
            rec['verdict'] = "muqatta'at, excluded (113)"
            rec['first_cls'] = rec['last_cls'] = rec['verdict']
        elif musk:
            rec['first_cls'] = G.cls_edge(toks[0]['w'], exp[0], first=True)
            rec['last_cls'] = G.cls_edge(toks[-1]['w'], exp[-1])
            ok = all(c.startswith(G.PASS_PREFIX) or c == 'UNEXPLAINED' for c in (rec['first_cls'], rec['last_cls']))
            # muqatta'at heard as letter names: one token whose letters are the ayah's letters
            heard = re.sub('[اويى]', '', G.norm(rec['first_heard'])); want = G.norm(exp[0])
            it = iter(heard)
            names_ok = all(c in it for c in want) and 0 < len(heard) <= len(want) + 2
            rec['verdict'] = "muqatta'at heard as letter names" if names_ok else 'UNEXPLAINED'
            rec['first_cls'] = rec['verdict'] if names_ok else rec['first_cls']
            rec['last_cls'] = rec['verdict'] if names_ok else rec['last_cls']
        else:
            rec['first_cls'] = G.cls_edge(toks[0]['w'], exp[0], first=True)
            rec['last_cls'] = G.cls_edge(toks[-1]['w'], exp[-1])
            ok = rec['first_cls'].startswith(G.PASS_PREFIX) and rec['last_cls'].startswith(G.PASS_PREFIX)
            rec['verdict'] = 'pass' if ok else 'UNEXPLAINED'
        if rec.get('verdict') == 'UNEXPLAINED' and name in WINDOW:
            rec['verdict'] = WINDOW[name]
            rec['window_verdict'] = True
        rec['envelope'] = env(os.path.join(ROOT, 'main441', '128', name + '.mp3'))
        out.append(rec)
    doc = {'surah': s3, 'rows': out, 'reference_sha256':
           'bf4f57b968d03f4131c070b1e285da9be0e0a108a21c910e872801ca273312c8'}
    json.dump(doc, open(os.path.join(ROOT, 'work', 's6_edges_%s.json' % s3), 'w'), ensure_ascii=False, indent=1)
    passed = sum(1 for r in out if r.get('verdict') == 'pass')
    print(s3, 'rows', len(out), 'pass', passed,
          'unexplained', [r['file'] for r in out if r.get('verdict') == 'UNEXPLAINED'],
          'muskil', [r['file'] for r in out if 'muqatta' in str(r.get('verdict'))])
    tails = [r['envelope']['tail_silence_s'] for r in out if r.get('envelope')]
    if tails:
        print('tail silence s: min %.2f median %.2f max %.2f  voiced at last sample: %d'
              % (min(tails), sorted(tails)[len(tails)//2], max(tails), sum(1 for t in tails if t < 0.05)))

if __name__ == '__main__':
    main()
