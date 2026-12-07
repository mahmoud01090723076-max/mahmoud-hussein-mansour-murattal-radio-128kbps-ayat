"""wordowner.py SURAHS - who owns the words at a seam.

Every other seam screen measures sound: whether voice runs through the boundary. None of them asks
which AYAH the words belong to, and the two defects that look identical to a continuity screen are
separated by exactly that question.

  026010|026011, S4's find: 026010's read ends on its own last word الظالمين and then hears قوم and
  فرعون, both voiced. 26:11 is قوم فرعون ألا يتقون and 026011's file opens on ألا يتقون. The cut is
  two words late: nothing is lost from the corpus, and 026011 is missing its own opening. The seam is
  exact, 0.0 ms overlap, and the continuity screen is right that sound runs through it - sound is not
  the question.

  The mirror case: file N+1's read opens with words that belong to the TAIL of ayah N. That is the
  reciter repeating, and the owner cleared it at 71485794. Same table shape, opposite conclusions.

The test, per seam:
  LATE CUT      the tokens file N's read produced after its own last reference word match the OPENING
                of ayah N+1's reference. File N+1 is incomplete; the words are in the wrong file.
  REPETITION    the tokens file N+1's read produced before its own first reference word match the TAIL
                of ayah N's reference. Owner-cleared class, not a defect.
  no verdict    neither matches: the seam has nothing to say about ownership.

It reports and does not re-cut. Reads: work/<READSRC>/<ED>/, reference: work/tools/quran-uthmani.txt.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_wf, surplus

ROOT = os.environ.get('SPANROOT', '/tmp/w13')
SRC = os.environ.get('READSRC', 'mainread')
ED = os.environ.get('ED', '128')
TOL = float(os.environ.get('OWNER_TOL', '0.6'))


def _anchor(h, e):
    """The anchor is the reference word ITSELF, not a similar one. A loose threshold anchors on the
    wrong token: in the repetition fixture the first heard token ٱلْقَوْمَ scored above 0.75 against
    قَوْمَ, so the leading run came back empty and the screen could not see the repetition it was
    built to see. Exact after folding first, then a high bar, and nothing else."""
    if surplus.norm(h) == surplus.norm(e):
        return True
    return surplus.sim(surplus.norm(h), surplus.norm(e)) >= 0.9


def trailing_after_last_word(heard, exp):
    """tokens heard after the last token that IS the ayah's last word."""
    e = exp[-1]
    for i in range(len(heard) - 1, -1, -1):
        if _anchor(heard[i], e):
            return heard[i + 1:]
    return None


def leading_before_first_word(heard, exp):
    """tokens heard before the first token that IS the ayah's first word."""
    e = exp[0]
    for i in range(len(heard)):
        if _anchor(heard[i], e):
            return heard[:i]
    return None


def score(heard, exp):
    if not heard or not exp:
        return 0.0
    n = min(len(heard), len(exp))
    return sum(surplus.sim(heard[i], exp[i]) for i in range(n)) / n


def main():
    ref = grade_wf.load_ref()
    surplus.SRC = SRC
    d = os.path.join(ROOT, 'work', SRC, ED)
    names = sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json'))
    want = sys.argv[1].split(',') if len(sys.argv) > 1 else None
    if want:
        names = [n for n in names if n[:3] in [w.zfill(3) for w in want]]
    rows = []
    for a, b in zip(names, names[1:]):
        if a[:3] != b[:3]:
            continue
        ha, hb = surplus.read_words(a, ED), surplus.read_words(b, ED)
        ea, eb = surplus.expected(a, ref), surplus.expected(b, ref)
        if not ha or not hb or not ea or not eb:
            continue
        late = rep = None
        tr = trailing_after_last_word([w[0] for w in ha], ea)
        if tr:
            s = score([surplus.norm(x) for x in tr], [surplus.norm(x) for x in eb[:len(tr)]])
            if s >= TOL:
                late = (tr, round(s, 2))
        ld = leading_before_first_word([w[0] for w in hb], eb)
        if ld:
            s = score([surplus.norm(x) for x in ld], [surplus.norm(x) for x in ea[-len(ld):]])
            if s >= TOL:
                rep = (ld, round(s, 2))
        rows.append({'seam': '%s|%s' % (a, b), 'late_cut': late, 'repetition': rep,
                     'trailing': tr, 'leading': ld})
    late = [r for r in rows if r['late_cut']]
    rep = [r for r in rows if r['repetition']]
    print('wordowner: %d seam(s) compared, %d LATE CUT, %d repetition' % (len(rows), len(late), len(rep)))
    for r in late:
        print('  LATE CUT %s: file N hears its next ayah opening %s (score %.2f) - file N+1 is missing its own opening'
              % (r['seam'], r['late_cut'][0], r['late_cut'][1]))
    for r in rep:
        print('  REPETITION %s: file N+1 opens on ayah N tail %s (score %.2f) - owner-cleared class, not a defect'
              % (r['seam'], r['repetition'][0], r['repetition'][1]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
