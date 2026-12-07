"""grade_edges.py SURAH - per-file edge record from the whole-file read (128k).

Fields per row: first_heard, last_heard, first_expected, last_expected, n, expected, diff,
verdict, instrument, transcript, plus the surplus screen fields and the seam adjudication.

Grading is SOFT: a heard token passes if it is the reference word rendered by this reader
(exact after folding, orthographic variant, imla'i ending, recogniser spelling, fragment).
Classes that never open a row: imla'i last word (111), opening-word fusion (112), muqatta'at as
letter names (113), recogniser punctuation (114), recogniser spelling of one letter, and a short
count defaulting to the read (115).

Dagger alef (U+0670) is folded to alef before comparison: the reference spells العالمين with a
superscript alef, so a normaliser that strips it compares against a word the reference does not
write.
"""
import json, os, re, sys, difflib, subprocess
ROOT = os.environ.get('SPANROOT', '/tmp/wS2')
DIAC = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0653-\u0655\u06D6-\u06ED\u0640]')
INSTRUMENT = ("faster-whisper 1.2.1, model small, int8, CPU, language ar, beam 1, "
              "word_timestamps on, vad_filter off (passed explicitly), unpadded, "
              "one whole-file read per delivered file, 128 kbps edition")


def norm(w):
    if not w:
        return ''
    w = w.replace('\u0670', 'ا')   # dagger alef is a letter, not a diacritic
    w = w.replace('\u0671', 'ا').replace('ٱ', 'ا').replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
    w = DIAC.sub('', w)
    w = re.sub(r'[^\u0621-\u064A]', '', w)
    return w.replace('ى', 'ي').replace('ة', 'ه')


def bism_norm(w):
    """BISM matching folds the dagger alef away, because الرحمن is written with a superscript
    alef and would otherwise read الرحمان."""
    return norm(w.replace('\u0670', ''))


def lev(a, b):
    if a == b:
        return 0
    if not a or not b:
        return max(len(a), len(b))
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def loose(w):
    w = norm(w)
    w = re.sub(r'[ىي]', 'ي', w)
    w = re.sub(r'[هة]', 'ه', w)
    w = re.sub(r'[أإآٱا]', 'ا', w)
    w = re.sub(r'[ؤئء]', 'ء', w)
    return re.sub(r'(.)\1+', r'\1', w)


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    return 1.0 if a == b else difflib.SequenceMatcher(None, a, b).ratio()


FIN = re.compile(r'^.+[اهيءو]$')


def cls(heard, exp):
    if not heard:
        return 'no token'
    if norm(heard) == norm(exp):
        return 'exact'
    if loose(heard) == loose(exp):
        return 'orthographic'
    if FIN.match(norm(heard)) and FIN.match(norm(exp)) and norm(heard)[:-1] == norm(exp)[:-1]:
        return 'final-vowel'
    if norm(heard) and norm(heard) in norm(exp):
        return 'fragment-of-word'
    if lev(norm(heard), norm(exp)) <= 1:
        return 'one-letter'
    if sim(heard, exp) >= 0.75:
        return 'recogniser-spelling'
    return 'MISMATCH'


PASS = {'exact', 'orthographic', 'final-vowel', 'fragment-of-word', 'recogniser-spelling', 'one-letter',
        'muqattaat'}
BISM = ['بسم', 'الله', 'الرحمن', 'الرحيم']
MUQLETTERS = set('المصكهيعصطهسقرنح')
# the 29 muqatta'at as they appear at the head of an ayah, diacritic-free and normed
MUQSET = {'الم', 'المص', 'المر', 'كهيعص', 'طه', 'طس', 'طسم', 'يس', 'ص', 'حم', 'عسق',
          'حمعسق', 'ق', 'ن'}
# rule 113 as the owner's module states it: the 29 surah openings, derived from the reference text
MUQOPEN = set(json.load(open(os.path.join(ROOT, 'work', 'tools', 'muqattaat.json'),
                             encoding='utf-8'))['openings'])
VOWELMARKS = '\u064b\u064c\u064d\u064e\u064f\u0650\u0651'


def is_muq_head(raw):
    """A muqatta'at word carries madda/sukun/dagger marks, never a fatha, damma, kasra,
    shadda or tanwin - so أَلَمْ and أَلَّا (normed 'الم' and 'الا') are ordinary words."""
    if not raw:
        return False
    if any(ch in raw for ch in VOWELMARKS):
        return False
    return norm(raw) in MUQSET

ref = {}
for line in open(os.path.join(ROOT, 'work', 'tools', 'quran-uthmani.txt'), encoding='utf-8'):
    p = line.rstrip('\n').split('|')
    if len(p) < 3:
        continue
    ref['%03d%03d' % (int(p[0]), int(p[1]))] = p[2]


HEADWIN_DIR = os.path.join(ROOT, 'work', 'headwin')
HEADWIN_INSTRUMENT = ("faster-whisper 1.2.1, model small, int8, CPU, language ar, beam 1, word_timestamps on, "
                      "condition_on_previous_text False, vad_filter off, the first 5.0 s of the file alone, no "
                      "lead-in, written to /tmp - no delivered file is cut or changed")
_MODEL = [None]


def head_window(name, ed=None, dur=5.0):
    """Rule 115 at the head: a 5 s window of the file's own opening, read alone, so a head-edge open
    can be settled without touching the delivered file. Cached under work/headwin/."""
    os.makedirs(HEADWIN_DIR, exist_ok=True)
    cp = os.path.join(HEADWIN_DIR, name + ('' if dur == 5.0 else '_%gs' % dur) + '.json')
    if os.path.exists(cp):
        d = json.load(open(cp, encoding='utf-8'))
        return [(t['w'], t['s'], t['e']) for t in d['tokens']]
    ed = ed or os.environ.get('ED', '128')
    src = os.path.join(ROOT, 'repo' + ed, name + '.mp3')
    wav = '/tmp/hw_%s.wav' % name
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '0', '-t', str(dur), '-i', src,
                    '-ac', '1', '-ar', '16000', wav], check=True)
    if _MODEL[0] is None:
        from faster_whisper import WhisperModel
        _MODEL[0] = WhisperModel('small', device='cpu', compute_type='int8')
    segs, info = _MODEL[0].transcribe(wav, language='ar', beam_size=1, condition_on_previous_text=False,
                                      word_timestamps=True, vad_filter=False)
    toks = []
    for sg in segs:
        for w in (sg.words or []):
            if norm(w.word):
                toks.append({'w': w.word.strip(), 's': round(w.start, 2), 'e': round(w.end, 2)})
    json.dump({'file': name, 'instrument': HEADWIN_INSTRUMENT, 'tokens': toks},
              open(cp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return [(t['w'], t['s'], t['e']) for t in toks]


def head_window_clears(exp, hw):
    """Rule 115 at the head. Two things have to hold, and the order matters:
    1. the window's FIRST token must not be the ayah's second or third word - if it is, the file
       opens mid-ayah and the row is a real head cut, not a render;
    2. the ayah's words 2, 3, 4 must then turn up in the window in order, at least two of them.
    A file whose opening carries the ayah's later words in order from 0.00 s has its first word
    present; the whole-file read rendered that word short and the window shows what it left out."""
    if len(hw) < 3 or len(exp) < 3:
        return 'not settled: too short to test'
    if any(sim(hw[0][0], exp[k]) >= 0.75 for k in (1, 2) if k < len(exp)):
        return 'NOT cleared: the window opens on word %d of the ayah' % 2
    j, matched, at = 1, 0, []
    for k in range(1, min(5, len(exp))):
        while j < len(hw) and sim(hw[j][0], exp[k]) < 0.75:
            j += 1
        if j >= len(hw):
            break
        matched += 1
        at.append('%s@%.2f' % (hw[j][0], hw[j][1] or 0.0))
        j += 1
    if matched >= 2:
        return ('cleared: the head window hears the ayah\'s words in order from 0.00 s (%s), so the '
                'file opens on its first word and the whole-file read rendered it short' % ', '.join(at))
    return 'not settled: only %d of the next words found in the window' % matched


def expected(name):
    if name.endswith('000'):
        return list(BISM)
    t = ref.get(name, '')
    if not t:
        return None
    toks = [x for x in t.split() if norm(x)]
    if name.endswith('001') and [bism_norm(x) for x in toks[:4]] == [bism_norm(x) for x in BISM]:
        toks = toks[4:]
    return toks


def read_words(name):
    p = None
    for d in ('mainread_std', 'mainread'):
        c = os.path.join(ROOT, 'work', d, '128', name + '.json')
        if os.path.exists(c):
            p = c
            break
    if p is None:
        return None
    d = json.load(open(p, encoding='utf-8'))
    if isinstance(d, dict):
        d = d.get('words') or []
    out = []
    for x in d:
        w = (x.get('w') or '').strip()
        if not norm(w):
            continue
        if re.fullmatch(r'[0-9.,%:،؛-]+', w):
            continue
        out.append((w, x.get('s'), x.get('e')))
    return out


def locate_last(heard, exp):
    """The ayah's last word is the LAST token that matches it, not the best-scoring one: a short
    word inside the ayah can outscore the real last word when the reader adds the article
    (رحم scores 0.857 against رحيم, الرحيم only 0.800), and taking the best would call the rest of
    the ayah surplus."""
    e = norm(exp[-1])
    best = 0.0
    for i in range(len(heard) - 1, max(-1, len(heard) - 7), -1):
        sc = sim(heard[i][0], e)
        best = max(best, sc)
        if sc >= 0.75:
            return i, sc
    return None, best


def is_subseq(small, big):
    it = iter(big)
    return all(c in it for c in small)


def head_fusion(heard, exp):
    """rule 112: the ayah's first word taken into one token with its neighbour, one letter
    elided (واتل heard as وتلوا). The word is inside the token; nothing is lost."""
    h, e = norm(heard), norm(exp)
    if len(e) < 3 or len(h) < 3:
        return False
    if is_subseq(e, h):
        return True
    for i in range(len(e)):
        if is_subseq(e[:i] + e[i + 1:], h):
            return True
    return False


def muq_ok(exp, heard):
    if len(exp) != 1:
        return False
    e = norm(exp[0])
    if not e or not set(e) <= MUQLETTERS:
        return False
    return len(heard) > 1


def grade(surah):
    s3 = '%03d' % surah
    tp = os.path.join(ROOT, 'work', 'spans_%s.json' % s3)
    table = json.load(open(tp, encoding='utf-8'))
    sur = json.load(open(os.path.join(ROOT, 'work', 'surplus_%s.json' % s3), encoding='utf-8'))['per_file']
    tcp = os.path.join(ROOT, 'work', 'tailcheck_%s.json' % s3)
    tc = json.load(open(tcp, encoding='utf-8')) if os.path.exists(tcp) else {}
    rows = []
    for r in table['files']:
        n = r['file']
        exp = expected(n)
        hd = read_words(n)
        if exp is None or hd is None:
            rows.append({'file': n, 'verdict': 'no read', 'instrument': INSTRUMENT})
            continue
        fh = hd[0][0] if hd else None
        lh = hd[-1][0] if hd else None
        i_last, lastsim = locate_last(hd, exp) if hd else (None, 0.0)
        surplus = [hd[i][0] for i in range(i_last + 1, len(hd))] if i_last is not None else None
        c_first = cls(fh, exp[0]) if fh else 'no token'
        # rule 113: the muqatta'at is heard as letter names, so the head token is a letter name
        # (ألف, لا, ميمر) and never the written word - that shape never opens a row
        if is_muq_head(exp[0]):
            c_first = 'muqattaat'
        head_excluded = n in MUQOPEN
        c_last = cls(lh, exp[-1]) if lh else 'no token'
        fusion = bool(fh) and ((len(hd) < len(exp) and norm(exp[0]) and norm(exp[0]) in norm(fh))
                               or head_fusion(fh, exp[0]))
        muq = muq_ok(exp, hd)
        if surplus:
            verdict = 'LATE-CUT candidate'
            detail = 'surplus: ' + ' '.join(surplus)
        elif i_last is None:
            env = tc.get(n, {}).get('last_speech_end_s')
            rlw = hd[-1][2] if hd else None
            gap = round(env - rlw, 2) if (env is not None and rlw is not None) else None
            if gap is not None and gap <= 0.3:
                verdict = 'read collapse (last token garbled, envelope silent where the read stopped)'
                detail = ('last expected word not found (best sim %.2f); the envelope stops %.2f s past the '
                          'read\'s last word, so no speech runs past where the read stopped' % (lastsim, gap))
            else:
                verdict = 'EARLY-CUT candidate'
                detail = ('last expected word not found (best sim %.2f); envelope runs %s s past the read\'s '
                          'last word' % (lastsim, gap))
        elif c_last not in PASS and not fusion:
            verdict = 'open: last word'
            detail = 'last heard %s vs %s (%s)' % (lh, exp[-1], c_last)
        elif c_first not in PASS and not fusion and not head_excluded:
            verdict = 'open: first word'
            detail = 'first heard %s vs %s (%s)' % (fh, exp[0], c_first)
        elif head_excluded:
            # rule 113: a muqatta'at is heard as letter names, so the head edge of these files
            # cannot be scored at all - excluded, not passed. The last edge above is still scored.
            verdict = 'excluded: muqattaat (rule 113)'
            detail = 'head edge not scored (first heard %s for %s); last word %s' % (fh, exp[0], c_last)
        else:
            verdict = 'pass'
            detail = 'first %s, last %s' % (c_first, c_last)
        open_class = None
        if verdict.startswith('excluded'):
            open_class = 'rule 113'
        elif verdict == 'open: first word':
            open_class = ('head render, count complete (n>=expected, so no word is missing)'
                          if len(hd) >= len(exp) else 'head render, count short by %d' % (len(exp) - len(hd)))
        elif verdict == 'open: last word':
            open_class = 'last render'
        rows.append({'file': n, 'open_class': open_class, 'first_heard': fh, 'last_heard': lh,
                     'first_expected': exp[0], 'last_expected': exp[-1],
                     'n': len(hd), 'expected': len(exp), 'diff': len(hd) - len(exp),
                     'verdict': verdict, 'detail': detail, 'instrument': INSTRUMENT,
                     'first_class': c_first, 'last_class': c_last,
                     'fusion': fusion, 'muqattaat': muq,
                     'transcript': ' '.join(x[0] for x in hd),
                     'surplus_count': len(surplus) if surplus is not None else None,
                     'surplus_tokens': surplus,
                     'reached_last_word': i_last is not None,
                     'last_word_end_s': hd[-1][2] if hd else None,
                     'silence_after_speech_s': sur.get(n, {}).get('silence_after_speech_s'),
                     'dur_s': r.get('dur_s'),
                     'tail_silence_s': tc.get(n, {}).get('tail_silence_s'),
                     'envelope_last_speech_end_s': tc.get(n, {}).get('last_speech_end_s'),
                     'voiced_at_end': tc.get(n, {}).get('voiced_at_end')})

    # a surplus is only a LATE CUT if it carries the NEXT ayah's opening; a repeat of this
    # ayah's own tail is the reader repeating himself, which the cut rule keeps inside the file
    byname = {r['file']: r for r in rows}
    for i, r in enumerate(rows):
        if not r['verdict'].startswith('LATE'):
            continue
        n = r['file']
        nxt = '%03d%03d' % (int(n[:3]), int(n[3:]) + 1)
        nexp = expected(nxt)
        cur = expected(n)
        toks = r.get('surplus_tokens') or []
        if nexp and toks and sim(toks[0], nexp[0]) >= 0.75:
            r['late_adjudication'] = ('LATE CUT: the surplus opens on %s, the first word of %s'
                                      % (nexp[0], nxt))
        elif cur and toks and len(cur) >= len(toks) and all(sim(a, b) >= 0.75 for a, b in zip(toks, cur[-len(toks):])):
            r['late_adjudication'] = ('not a cut fault: the surplus repeats this ayah own tail (%s), '
                                      'a repeat inside the file, not the next ayah opening'
                                      % ' '.join(cur[-len(toks):]))
        else:
            r['late_adjudication'] = ('open: the surplus matches neither the next ayah opening nor '
                                      'this ayah own tail - needs ears or a window')
    order = [r['file'] for r in rows]
    for i, r in enumerate(rows):
        if not r['verdict'].startswith('EARLY'):
            continue
        cand = order[i + 1] if i + 1 < len(order) else None
        if cand is None:
            r['seam_verdict'] = ('not adjudicated: this is the last file of the slice, so the next '
                                 'file is outside it')
            continue
        nx = byname[cand]
        r['next_file'] = cand
        r['next_first_heard'] = nx.get('first_heard')
        r['next_first_expected'] = nx.get('first_expected')
        sc = sim(nx.get('first_heard') or '', r.get('last_expected') or '')
        r['missing_word_sim_at_next_head'] = round(sc, 3)
        if sc >= 0.75:
            r['seam_verdict'] = 'DEFECT: the missing word %s is at the head of %s' % (r.get('last_expected'), cand)
        else:
            r['seam_verdict'] = ('not a defect: %s opens on its own first word %s, so nothing is '
                                 'missing and the finding is about the reader'
                                 % (cand, nx.get('first_expected')))

    late = [r['file'] for r in rows if r['verdict'].startswith('LATE')]
    early = [r['file'] for r in rows if r['verdict'].startswith('EARLY')]
    openrows = [r['file'] for r in rows if r['verdict'].startswith('open')]
    nopass = [r['file'] for r in rows if r['verdict'] == 'no read']
    excl = [r['file'] for r in rows if r['verdict'].startswith('excluded')]
    passed = [r['file'] for r in rows if r['verdict'] == 'pass']
    # every head-edge open gets the 5 s head window, so the row carries what the opening actually
    # says rather than only what the whole-file read made of it
    for r in rows:
        if r['verdict'] == 'open: first word':
            try:
                hw = head_window(r['file'])
            except Exception as e:
                r['head_window'] = 'not read: %s' % e
                continue
            r['head_window'] = ' '.join('%s@%.2f' % (t[0], t[1] or 0.0) for t in hw[:6])
            r['head_window_instrument'] = HEADWIN_INSTRUMENT
            ex = expected(r['file']) or []
            r['head_verdict'] = head_window_clears(ex, hw)
            if str(r['head_verdict']).startswith('not settled'):
                hw8 = head_window(r['file'], dur=8.0)
                r['head_verdict'] = head_window_clears(ex, hw8)
                r['head_window'] = ' '.join('%s@%.2f' % (t[0], t[1] or 0.0) for t in hw8[:8])
                r['head_window_note'] = 'settled on an 8.0 s window: the 5.0 s window held too few tokens to test'

    doc = {'surah': s3, 'files': len(rows), 'pass': len(passed), 'late_cut_candidates': late,
           'early_cut_candidates': early, 'open_rows': openrows, 'no_read': nopass,
           'instrument': INSTRUMENT,
           'normaliser': ('strips harakat, tanwin, shadda, sukun, maddah, hamza forms folded to alef, '
                          'tatweel, waqf marks, and everything outside U+0621-U+064A; dagger alef '
                          'U+0670 is folded to alef BEFORE stripping, not dropped'),
           'grading': ('soft comparison against the reader\'s own rendering of the reference word; '
                       'classes that never open a row: imla\'i last word (111), opening-word fusion '
                       '(112), muqatta\'at as letter names (113), recogniser punctuation (114), '
                       'recogniser spelling of one letter; a short count defaults to the read (115)'),
           'rows': rows}
    json.dump(doc, open(os.path.join(ROOT, 'work', 'edges_%s.json' % s3), 'w'), ensure_ascii=False, indent=1)
    hw_ok = [r['file'] for r in rows if str(r.get('head_verdict', '')).startswith('cleared')]
    print(s3, 'files', len(rows), 'pass', len(passed), 'late', len(late), 'early', len(early),
          'open', len(openrows), 'head-window-cleared', len(hw_ok), 'excluded', len(excl),
          'noread', len(nopass))
    for r in rows:
        if r['verdict'] != 'pass' and r['verdict'] != 'excluded: muqattaat (rule 113)':
            print('  ', r['file'], r['verdict'], '|', r.get('detail'), '| n', r.get('n'), 'of',
                  r.get('expected'), '|', r.get('seam_verdict', ''))
    return doc


if __name__ == '__main__':
    for s in sys.argv[1].split(','):
        grade(int(s))
