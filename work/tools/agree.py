"""agree.py SURAHS - the agreement test. Both graders must return the same class for the same stored
edge. A difference is a failure with a row name on it, not a definition with a footnote. Reads the
stored transcript and expected edges in work/spans_<surah>.json, so it needs no audio."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_wf, rule122
ROOT = os.environ.get('SPANROOT', '/tmp/w13')
bad = rows = 0
for s3 in sys.argv[1].split(','):
    t = json.load(open(os.path.join(ROOT, 'work', 'spans_%s.json' % s3.zfill(3)), encoding='utf-8'))
    for r in t['files']:
        if not r.get('transcript'):
            continue
        rows += 1
        for edge, h, e, first in (('first', r['first_heard'], r['first_expected'], True),
                                  ('last', r['last_heard'], r['last_expected'], False)):
            a = grade_wf.cls_edge(h, e, first)
            b = rule122.base_class(h, e, first)
            if a != b:
                bad += 1
                print('MISMATCH %s %s grade_wf=%r rule122=%r' % (r['file'], edge, a, b))
print('agree.py: %d rows, %d edge comparisons, %d mismatches' % (rows, rows * 2, bad))
if rows == 0:
    # this tree's spans rows are alignment records and carry no first_heard/last_heard, so a run here
    # compares nothing. Zero comparisons must not read as agreement holding: see agree_reads.py.
    print('agree.py: nothing compared - NOT a pass; use agree_reads.py over the reads')
    sys.exit(2)
sys.exit(1 if bad else 0)
