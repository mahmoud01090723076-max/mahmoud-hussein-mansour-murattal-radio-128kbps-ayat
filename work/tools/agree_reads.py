"""agree_reads.py [--inject] - the agreement test against the rows this tree actually stores.

agree.py compares edge classes stored in work/spans_<surah>.json. Those rows in this tree are
alignment records (start, dur, cc, search) and carry no first_heard/last_heard, so agree.py can only
report zero comparisons here - and a zero-row run reads as a pass in a summary, which is worse than
no test at all (rule 160). This is the same comparison made against the rows that do exist: the whole
-file reads under work/<READSRC>/<ED>/, with the expected words taken from the reference.

For every read file it compares the two graders on the first and last edge:
    grade_wf.cls_edge(heard, expected, first)   vs   rule122.base_class(heard, expected, first)
A difference is a failure with a file name and the edge on it.

Exit codes: 0 = compared rows, no mismatch. 1 = mismatch. 2 = nothing compared (never a pass).
--inject breaks one side of the comparison - it makes rule122 return UNEXPLAINED for the first edge
it is asked about - to show the check can fail. Perturbing the heard word instead would prove nothing:
both graders read the same input and would move together. A check that has never been seen to fail
has not been seen to work.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_wf, rule122, surplus

ROOT = os.environ.get('SPANROOT', '/tmp/w13')
SRC = os.environ.get('READSRC', 'mainread_sample')
ED = os.environ.get('ED', '128')
inject = '--inject' in sys.argv

surplus.SRC = SRC          # read_words resolves under work/<SRC>/<ED>/
if inject:
    _orig = rule122.base_class
    def _broken(h, e, first=False):
        if not getattr(_broken, 'n', 0):
            _broken.n = 1
            return 'UNEXPLAINED'
        return _orig(h, e, first)
    rule122.base_class = _broken

ref = grade_wf.load_ref()
rdir = os.path.join(ROOT, 'work', SRC, ED)
if not os.path.isdir(rdir):
    print('agree_reads: no read directory %s - nothing compared, not a pass' % rdir)
    sys.exit(2)

names = sorted(f[:-5] for f in os.listdir(rdir) if f.endswith('.json'))
rows = comps = bad = skipped = 0
for n in names:
    hd = surplus.read_words(n, ED)
    exp = surplus.expected(n, ref)
    if not hd or not exp:
        skipped += 1
        continue
    rows += 1
    for edge, h, e, first in (('first', hd[0][0], exp[0], True), ('last', hd[-1][0], exp[-1], False)):
        comps += 1
        a = grade_wf.cls_edge(h, e, first)
        b = rule122.base_class(h, e, first)
        if a != b:
            bad += 1
            print('MISMATCH %s %s grade_wf=%r rule122=%r' % (n, edge, a, b))
print('agree_reads: %d read files (%d skipped, no reference ayah), %d edge comparisons, %d mismatches%s'
      % (rows, skipped, comps, bad, ' [INJECTED]' if inject else ''))
if comps == 0:
    print('agree_reads: nothing compared - not a pass')
    sys.exit(2)
sys.exit(1 if bad else 0)
