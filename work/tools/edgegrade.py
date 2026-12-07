import json, os, sys
ROOT = os.path.expanduser('~/work/repo')
os.environ['SPANROOT'] = ROOT
sys.path.insert(0, os.path.join(ROOT, 'work', 'tools'))
import grade_wf as G
from collections import Counter
ED = '128'
REF = os.path.join(ROOT, 'work', 'tools', 'quran-uthmani.txt')
ref = G.load_ref(REF)

def files_for(tables):
    names = []
    for t in tables:
        d = json.load(open(os.path.join(ROOT, 'work', os.path.basename(t)), encoding='utf-8'))
        names += [r['file'] for r in d['files']]
    return names

def grade(tables, out_path):
    names = files_for(tables)
    rows = []
    for name in names:
        exp = G.expected(name, ref)
        toks = G.read_tokens(name, ed=ED)
        rec = {'file': name}
        if toks is None:
            rec['status'] = 'no read'; rows.append(rec); continue
        if exp is None:
            rec['status'] = 'no reference'; rows.append(rec); continue
        if name in G.MUSKIL:
            rec['status'] = "muqatta'at, excluded (113)"; rows.append(rec); continue
        p = os.path.join(ROOT, 'work', 'mainread', ED, name + '.json')
        obj = json.load(open(p, encoding='utf-8'))
        dur = obj.get('dur_s'); ws = obj.get('words') or []
        last_e = ws[-1]['e'] if ws else None
        first_s = ws[0]['s'] if ws else None
        rec.update({
            'first_heard': toks[0], 'last_heard': toks[-1],
            'first_expected': exp[0], 'last_expected': exp[-1],
            'n': len(toks), 'expected': len(exp),
            'first_cls': G.cls_edge(toks[0], exp[0], first=True),
            'last_cls': G.cls_edge(toks[-1], exp[-1]),
            'dur_s': dur, 'first_word_start_s': first_s, 'last_word_end_s': last_e,
            'tail_gap_s': round(dur - last_e, 2) if (dur is not None and last_e is not None) else None,
        })
        okf = rec['first_cls'].startswith(G.PASS_PREFIX)
        okl = rec['last_cls'].startswith(G.PASS_PREFIX)
        if okf and okl:
            rec['verdict'] = 'PASS'
        else:
            rec['verdict'] = 'FAIL:' + ('first' if not okf else '') + ('+' if (not okf and not okl) else '') + ('last' if not okl else '')
            if not okl:
                g = rec['tail_gap_s']
                if g is None:
                    rec['fault_candidate'] = 'undetermined (no envelope)'
                elif g > 0.40:
                    rec['fault_candidate'] = 'read fault (transcript ends %.2f s before file end)' % g
                else:
                    rec['fault_candidate'] = 'cut fault candidate (transcript reaches file end)'
            if not okf:
                rec['head_note'] = 'opening edge: transcript starts at %.2f s' % (first_s if first_s is not None else -1)
        rows.append(rec)
    graded = [r for r in rows if 'first_cls' in r]
    f_ok = sum(1 for r in graded if r['first_cls'].startswith(G.PASS_PREFIX))
    l_ok = sum(1 for r in graded if r['last_cls'].startswith(G.PASS_PREFIX))
    both = sum(1 for r in graded if r['verdict'] == 'PASS')
    summary = {
        'tables': tables, 'rows': len(rows), 'graded': len(graded),
        'not_graded': [r['file'] for r in rows if 'first_cls' not in r],
        'first_ok': f_ok, 'last_ok': l_ok, 'both_ok': both,
        'first_classes': dict(Counter(r['first_cls'] for r in graded)),
        'last_classes': dict(Counter(r['last_cls'] for r in graded)),
        'fails': [r for r in graded if r['verdict'] != 'PASS'],
        'instrument_ref': 'readfile.py work/tools, ED=128, local bytes from main HEAD clone',
        'ref_file': REF,
        'files': rows,
    }
    json.dump(summary, open(out_path, 'w'), ensure_ascii=False, indent=1)
    print('rows %d graded %d | first ok %d | last ok %d | both %d' % (len(rows), len(graded), f_ok, l_ok, both))
    print('last classes', summary['last_classes'])
    print('first classes', summary['first_classes'])
    for r in summary['fails']:
        print('FAIL', r['file'], r['verdict'], '| first', r['first_heard'], 'vs', r['first_expected'], '=>', r['first_cls'],
              '| last', r['last_heard'], 'vs', r['last_expected'], '=>', r['last_cls'], '| gap', r.get('tail_gap_s'), '|', r.get('fault_candidate', ''))
    return summary

if __name__ == '__main__':
    grade(sys.argv[1].split(','), sys.argv[2])
