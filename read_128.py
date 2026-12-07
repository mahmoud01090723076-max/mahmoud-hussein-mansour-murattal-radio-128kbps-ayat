import json, os, sys, time
from faster_whisper import WhisperModel
ROOT = os.environ.get('SPANROOT', '/tmp/wS2')
OUT = os.path.join(ROOT, 'work', 'mainread', '128')
os.makedirs(OUT, exist_ok=True)
model = WhisperModel('small', device='cpu', compute_type='int8')
names = sys.argv[1:]
for n in names:
    p = os.path.join(OUT, n + '.json')
    if os.path.exists(p):
        continue
    src = os.path.join(ROOT, 'repo128', n + '.mp3')
    t = time.time()
    segs, info = model.transcribe(src, language='ar', beam_size=1,
                                  word_timestamps=True, vad_filter=False)
    words = []
    for s in segs:
        for w in (s.words or []):
            words.append({'w': w.word, 's': round(w.start, 3), 'e': round(w.end, 3)})
    json.dump(words, open(p, 'w'), ensure_ascii=False)
    print(n, len(words), 'words', round(time.time() - t, 1), 's', flush=True)
