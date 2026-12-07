"""headwin.py FILE [FILE...] - rule 115 shape, at the head instead of the tail.

A head-edge open cannot be settled from the whole-file transcript: the reader may drop the opening
word for its own reasons. So the first 5 s are read alone, with 0 s of lead-in, on the same
instrument as work/tools/readfile.py. Nothing is cut out of a delivered file: the clip is written
to /tmp and the delivered file is untouched.
"""
import subprocess, sys, json, os
SR = 16000
def clip(src, a, b, wav):
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(b),'-i',src,'-ac','1','-ar',str(SR),wav], check=True)
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8')
for f in sys.argv[1:]:
    src = os.path.join('/tmp/wS2/repo128', f + '.mp3')
    wav = '/tmp/hw_%s.wav' % f
    clip(src, 0.0, 5.0, wav)
    segs, info = m.transcribe(wav, language='ar', beam_size=1, condition_on_previous_text=False,
                              word_timestamps=True, vad_filter=False)
    toks = []
    for sg in segs:
        for w in (sg.words or []):
            toks.append('%s@%.2f' % (w.word.strip(), w.start))
    print(f, '|', ' '.join(toks))
