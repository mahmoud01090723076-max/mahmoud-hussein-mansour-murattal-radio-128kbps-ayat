"""edgeclass.py - the one place an edge class is defined.

Both graders import this, so a class cannot exist in one and not the other. Two programs, one class
set: a lane quoting grade_wf and a lane quoting rule122 must be quoting the same definition, or the
gap between them reads as an audio difference when it is a definition.

The union of the two class sets that existed before this module:
  exact, imla'i ending (111), opening-word fusion (112), recogniser spelling one letter,
  recogniser spelling two letters, fragment of the word, UNEXPLAINED.

Rule 122's last-word distortion is NOT an edge class and is not here: it is a guarded decision that
needs the tail envelope and the surplus screen, and it stays where those numbers are.
"""
import json, os, re

DIAC = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0653-\u0655\u0670\u06D6-\u06ED\u0640]')
FINAL = set('اهيءو')
PASS_PREFIX = ('exact', "imla'i", 'opening-word', 'recogniser', 'fragment')


def norm(w):
    if not w:
        return ''
    w = w.replace('\u0671', 'ا').replace('ٱ', 'ا').replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
    w = w.replace('\u0670', 'ا')   # dagger alef is a LETTER: mktext --dagger-alif converts it, it is not stripped
    w = DIAC.sub('', w)
    w = re.sub(r'[^\u0621-\u064A]', '', w)   # rule 114: marks and punctuation stripped
    return w.replace('ى', 'ي').replace('ة', 'ه')


def norm_nodag(w):
    """the basmala comparison drops the dagger alef entirely, or الرحمن folds to الرحمان and the
    four-token test stops matching, which makes every surah-opening file look one edge wrong."""
    return norm(w.replace('\u0670', ''))


def lev(a, b):
    if a == b:
        return 0
    if abs(len(a) - len(b)) > 5:
        return 6
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if ca == cb else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def imlai(a, b):
    """rule 111: the same word with a different orthographic ending."""
    if not a or not b:
        return False
    if a.rstrip(''.join(FINAL)) == b.rstrip(''.join(FINAL)) and a.rstrip(''.join(FINAL)):
        return True
    for short, long_ in ((a, b), (b, a)):
        if len(long_) == len(short) + 1 and long_[:-1] == short and long_[-1] in FINAL:
            return True
        if len(long_) == len(short) + 2 and long_[:-2] == short and long_[-2:] in ('ها', 'يا'):
            return True
    return False


def same_word(h, e):
    """the same word underneath: close in edit distance and sharing most of its letters."""
    if not h or not e:
        return False
    d = lev(h, e)
    if d < 2 or d > 5:
        return False
    return lcs(h, e) >= max(2, int(0.6 * max(len(h), len(e))))


ORDER = ['exact', "imla'i ending (111)", 'opening-word fusion (112)', 'recogniser spelling, one letter',
         'recogniser spelling, two letters', 'fragment of the word (one letter)', 'fragment of the word',
         'UNEXPLAINED']


def _rank(c):
    return ORDER.index(c.split(' [')[0]) if c.split(' [')[0] in ORDER else len(ORDER)


# Rule 152, the muqatta'at opening. The FIRST version of this rule tested only that the head word's
# letters fall inside the muqatta'at letter set, and it over-cleared: أَلَّا strips to الا, every letter
# of which is a muqatta'at letter, so 011002 was cleared as a muqatta'at opening. It surfaced the way a
# wrong clearance does - 011 moved 119 to 120 of 124 with no audio change, and a pass count that moves
# while the audio does not is the tell. Kept here so the failing form is not retyped by the next lane.
#
# Two conditions, both required:
#   1. the head word must be one of the 29 muqatta'at FORMS after folding (work/tools/muqattaat.json
#      carries the 29 openings and their 13 distinct folded forms), not merely made of their letters;
#   2. it must carry no fatha, damma, kasra, shadda or tanwin, because a muqatta'at is written with
#      madda, sukun or a dagger alef and never a vowel.
# The near-miss that must stay open: أَلَّا (011002) fails both conditions. الٓمٓرٓ (013001) passes both.
VOWEL = set('\u064e\u064f\u0650\u0651\u064b\u064c\u064d')
_MUQ = None


def muq_forms():
    global _MUQ
    if _MUQ is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'muqattaat.json')
        _MUQ = set(json.load(open(p, encoding='utf-8')).get('forms') or [])
    return _MUQ


def muqattaat_form(w):
    """Rule 152, both conditions. See the comment above for the version this replaces."""
    if not w:
        return False
    if any(ch in VOWEL for ch in w):
        return False
    return norm(w) in muq_forms()


def edge_class(heard, exp, first=False):
    """Tried under both folds and the better result wins, exactly as rule 151 takes the best rung on a
    joined run. norm() turns the dagger alef U+0670 into a plain alef, right when it stands for a long a
    (العالمين) and wrong when it is silent (ذَٰلِكُم read ذلك): after the fold the reference is ذالكم at five
    letters against a heard ذلك at three, and a word nobody disputes fails. norm_nodag() drops the dagger
    instead. A word that passes under either fold passes, so the tool never has to decide per word whether
    the alef is long or silent, which is a judgement it cannot make."""
    if not heard:
        return 'no token'
    if first and muqattaat_form(heard):
        return "muqatta'at opening (152)"
    best, best_fold = None, None
    for fold in (norm, norm_nodag):
        c = _one(fold(heard), fold(exp), first)
        if best is None or _rank(c) < _rank(best):
            best, best_fold = c, fold.__name__
    if best_fold == 'norm_nodag' and _rank(best) < len(ORDER) - 1:
        return best + ' [dagger fold]'
    return best


def _one(h, e, first=False):
    if h == e:
        return 'exact'
    if imlai(h, e):
        return "imla'i ending (111)"
    if first and e and e in h:
        return 'opening-word fusion (112)'
    if lev(h, e) == 1:
        return 'recogniser spelling, one letter'
    if lev(h, e) == 2 and min(len(h), len(e)) >= 4:
        return 'recogniser spelling, two letters'
    if len(h) == 1 and h in e:
        # S2's class, named: 012058 heard و for وجاء. A one-letter heard token that is a letter of the
        # reference word is a fragment the recogniser dropped the rest of, not a row worth opening. The
        # class is named rather than left to the generic test so a lane can count it and a reader can
        # see which rule cleared the edge.
        return 'fragment of the word (one letter)'
    if h and e and (h in e or e in h):
        return 'fragment of the word'
    return 'UNEXPLAINED'
