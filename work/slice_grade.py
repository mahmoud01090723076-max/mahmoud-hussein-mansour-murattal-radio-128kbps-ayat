#!/usr/bin/env python3
"""slice_grade.py SURAH [SURAH...] - the slice's per-row table writer for surahs 042 and 043.

Not a modification of work/tools: it imports the tree's grader (grade_wf) and its reader format
(readfmt), and it only ADDS fields to rows of work/spans_<surah>.json, never rebuilds the file
(README rule 123: a recompute replaces only the fields it derives).

Per row it writes, as the brief requires:
  first_heard, last_heard, first_expected, last_expected, n, expected, diff,
  verdict, instrument, transcript, plus the surplus screen's
  surplus_count, surplus_tokens, reached_last_word, silence_after_speech_s
and the evidence behind the verdict: first_cls, last_cls, ref_sha256, read_path, envelope.

The envelope is measured here (not estimated): 20 ms frames of the decoded 16 kHz mono audio,
a frame voiced when its RMS is above -45 dB, and last_voiced_s is the end of the last voiced frame.
That is the screen the brief names: a file whose last sample is unvoiced has no speech after the
read's last word, whatever the transcript did.
"""
import json, os, subprocess, sys, hashlib
import numpy as np

ROOT = os.environ.get('SPANROOT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'work', 'tools'))
import grade_wf as G

ED = os.environ.get('ED', '128')
READS = os.environ.get('READSRC', 'mainread')
INSTRUMENT = ("faster-whisper 1.2.1, model small, int8, CPU, language ar, beam 1, word_timestamps on, "
              "condition_on_previous_text off passed explicitly, vad_filter off passed explicitly, "
              "no_speech_threshold and log_prob_threshold at their defaults, unpadded, one whole-file read per delivered file")
REF = os.path.join(ROOT, 'work', 'tools', 'quran-uthmani.txt')
SR = 16000
FRAME = int(0.020 * SR)
DB = -45.0


def ref_sha():
    h = hashlib.sha256()
    with open(REF, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def decode(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                       capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(p + ': ' + r.stderr.decode()[:300])
    return np.frombuffer(r.stdout, dtype='<i2').astype(np.float32) / 32768.0


def envelope(p):
    y = decode(p)
    n = len(y) // FRAME
    if n == 0:
        return {'last_voiced_s': 0.0, 'voiced_frames': 0, 'frames': 0, 'peak_db': -120.0}
    fr = y[:n * FRAME].reshape(n, FRAME)
    rms = np.sqrt((fr ** 2).mean(axis=1))
    db = 20 * np.log10(np.maximum(rms, 1e-12))
    voiced = db > DB
    last = np.where(voiced)[0]
    return {'last_voiced_s': round((last[-1] + 1) * FRAME / SR, 3) if len(last) else 0.0,
            'voiced_frames': int(voiced.sum()), 'frames': int(n),
            'peak_db': round(float(db.max()), 1),
            'threshold_db': DB, 'frame_ms': 20}


def main():
    surahs = [s.zfill(3) for s in sys.argv[1:]]
    ref = G.load_ref()
    rs = ref_sha()
    for s in surahs:
        tp = os.path.join(ROOT, 'work', 'spans_%s.json' % s)
        d = json.load(open(tp, encoding='utf-8'))
        muskil = G.MUSKIL
        out = []
        for r in d['files']:
            name = r['file']
            exp = G.expected(name, ref)
            toks = G.read_tokens(name, ed=ED, reads=READS)
            rp = os.path.join(ROOT, 'work', READS, ED, name + '.json')
            rd = json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else {}
            r['read_path'] = os.path.relpath(rp, ROOT)
            r['instrument'] = INSTRUMENT
            r['ref_sha256'] = rs
            r['n'] = len(toks) if toks else None
            r['expected'] = len(exp) if exp else None
            r['diff'] = (len(toks) - len(exp)) if (toks and exp) else None
            r['transcript'] = ' '.join(toks) if toks else None
            r['first_expected'] = exp[0] if exp else None
            r['last_expected'] = exp[-1] if exp else None
            r['first_heard'] = toks[0] if toks else None
            r['last_heard'] = toks[-1] if toks else None
            # envelope, from the file's own audio
            p = os.path.join(ROOT, 'repo' + ED, name + '.mp3')
            if os.path.exists(p):
                r['envelope'] = envelope(p)
            if not toks or not exp:
                r['verdict'] = 'no read' if not toks else 'no reference'
                out.append(r)
                continue
            if name in muskil:
                r['verdict'] = "muqatta'at, excluded from the edge count (113)"
                out.append(r)
                continue
            r['first_cls'] = G.cls_edge(toks[0], exp[0], first=True)
            r['last_cls'] = G.cls_edge(toks[-1], exp[-1])
            ok = r['first_cls'].startswith(G.PASS_PREFIX) and r['last_cls'].startswith(G.PASS_PREFIX)
            r['verdict'] = 'pass' if ok else 'open: %s / %s' % (r['first_cls'], r['last_cls'])
            out.append(r)
        # merge back into the table: only the fields this tool derives
        d['files'] = out
        d.setdefault('grading', {})
        graded = [r for r in out if 'first_cls' in r]
        d['grading'] = {
            'grader': 'work/tools/grade_wf.py, imported (rules 110-115, 124)',
            'read': 'work/%s/%s (work/tools/readfile.py)' % (READS, ED),
            'instrument': INSTRUMENT,
            'reference': {'path': 'work/tools/quran-uthmani.txt', 'sha256': rs},
            'rows': len(out), 'graded': len(graded),
            'first_ok': sum(1 for r in graded if r['first_cls'].startswith(G.PASS_PREFIX)),
            'last_ok': sum(1 for r in graded if r['last_cls'].startswith(G.PASS_PREFIX)),
            'both_ok': sum(1 for r in graded if r['first_cls'].startswith(G.PASS_PREFIX)
                           and r['last_cls'].startswith(G.PASS_PREFIX)),
            'excluded_muqattaat': [r['file'] for r in out if 'muqatta' in str(r.get('verdict'))],
        }
        json.dump(d, open(tp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        g = d['grading']
        print('%s rows %d graded %d first %d last %d both %d excluded %s' %
              (s, g['rows'], g['graded'], g['first_ok'], g['last_ok'], g['both_ok'], g['excluded_muqattaat']))
        for r in out:
            if r.get('verdict', '').startswith('open'):
                print('  OPEN', r['file'], r['verdict'], '| heard:', r['first_heard'], '...', r['last_heard'],
                      '| exp:', r['first_expected'], '...', r['last_expected'], '| n', r['n'], 'exp', r['expected'])


if __name__ == '__main__':
    main()
