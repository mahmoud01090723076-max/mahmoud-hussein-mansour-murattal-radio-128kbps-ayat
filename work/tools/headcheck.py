import json, os, subprocess, sys, tempfile, time
ROOT = os.path.expanduser('~/work/repo')
os.environ['SPANROOT'] = ROOT
sys.path.insert(0, os.path.join(ROOT, 'work', 'tools'))
import grade_wf as G
ref = G.load_ref(os.path.join(ROOT, 'work', 'tools', 'quran-uthmani.txt'))
MUSK = G.MUSKIL
from faster_whisper import WhisperModel

def head_words(path, m, win=8.0):
    tmp = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-t', str(win), '-i', path,
                    '-ar', '16000', '-ac', '1', tmp], check=True)
    segs, _ = m.transcribe(tmp, language='ar', beam_size=1, condition_on_previous_text=False,
                           word_timestamps=True, vad_filter=False)
    ws = [w.word for s in segs for w in (s.words or [])]
    os.unlink(tmp)
    return ws

def main(table, mp3dir, out, budget):
    t0 = time.time()
    d = json.load(open(os.path.join(ROOT, 'work', table), encoding='utf-8'))
    names = [r['file'] for r in d['files']]
    prev = {}
    if os.path.exists(out):
        prev = {r['file']: r for r in json.load(open(out))['rows']}
    todo = [n for n in names if n not in prev]
    if not todo:
        print('all done'); return
    m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=1)
    rows = list(prev.values())
    for n in todo:
        if time.time() - t0 > budget:
            break
        exp = G.expected(n, ref)
        rec = {'file': n}
        if exp is None:
            rec['status'] = 'no reference'
        elif n in MUSK:
            rec['status'] = "muqatta'at (113)"
        else:
            ws = head_words(os.path.join(mp3dir, n + '.mp3'), m)
            toks = [w for w in ws if G.norm(w)]
            rec['first_heard'] = toks[0] if toks else None
            rec['first_expected'] = exp[0]
            rec['n_tokens_8s'] = len(toks)
            rec['head_cls'] = G.cls_edge(toks[0], exp[0], first=True) if toks else 'no token'
            rec['head_ok'] = rec['head_cls'].startswith(G.PASS_PREFIX)
        rows.append(rec)
    rows.sort(key=lambda r: r['file'])
    json.dump({'table': table, 'instrument': 'faster-whisper 1.2.1 small int8 CPU ar beam1 word_ts on, condition_on_previous_text off, vad_filter off, first 8.0 s window only',
               'rows': rows}, open(out, 'w'), ensure_ascii=False, indent=1)
    done = [r for r in rows if 'head_ok' in r]
    bad = [r['file'] for r in done if not r['head_ok']]
    print('rows %d done %d ok %d bad %d left %d' % (len(rows), len(done), len(done) - len(bad), len(bad),
          len([n for n in names if n not in {r['file'] for r in rows}])))
    print('bad heads:', bad[:15])
    for r in done:
        if not r['head_ok']:
            print(' ', r['file'], r['first_heard'], 'vs', r['first_expected'], r['head_cls'])

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]))
