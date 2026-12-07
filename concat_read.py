"""concat_read.py FILE_A FILE_B [TAIL_S] [HEAD_S] - read a seam as one stream (rule 126)."""
import json, os, subprocess, sys
import numpy as np
ROOT = os.environ.get('SPANROOT', '/tmp/wS2')
SR = 16000


def load(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(p + ': ' + r.stderr.decode()[:200])
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)


def main():
    a, b = sys.argv[1], sys.argv[2]
    tail = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5
    head = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
    ya = load(os.path.join(ROOT, 'main441', '128', a + '.mp3'))
    yb = load(os.path.join(ROOT, 'main441', '128', b + '.mp3'))
    sa, sb = ya[-int(tail * SR):], yb[:int(head * SR)]
    y = np.concatenate([sa, sb])
    audio = y.astype(np.float32)
    from faster_whisper import WhisperModel
    m = WhisperModel('small', device='cpu', compute_type='int8')
    segs, _ = m.transcribe(audio, language='ar', beam_size=1, condition_on_previous_text=False,
                           word_timestamps=True, vad_filter=False)
    words = [{'w': w.word, 's': round(w.start, 2), 'e': round(w.end, 2)} for s in segs for w in (s.words or [])]
    off = len(sa) / SR
    out = [{'w': w['w'], 'seam_s': w['s'], 'in_file': a if w['s'] < off else b,
            'file_s': round(w['s'] - (off - tail), 2) if w['s'] < off else round(w['s'] - off, 2)} for w in words]
    print(json.dumps({'a': a, 'b': b, 'boundary_in_stream_s': round(off, 3), 'words': out},
                     ensure_ascii=False, indent=1))
    json.dump({'a': a, 'b': b, 'tail_s': tail, 'head_s': head, 'boundary_in_stream_s': round(off, 3),
               'words': out,
               'instrument': 'faster-whisper 1.2.1 small int8 CPU ar beam 1 word_timestamps on vad_filter off, concatenated seam stream'},
              open(os.path.join(ROOT, 'work', 'concat_%s_%s.json' % (a, b)), 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
