"""Seam continuity: a cut inside continuous sound, which no other screen sees.

Every other screen reads one side of a seam or the text either side of it. A cut can land inside a
continuous sound with the position right, the identity right and the word complete as letters -
011109 is the case: the owner heard it and said the ayah is not complete, because the cut falls
inside the madd of منقوص. The tell is not silence on one side; it is continuity across the join.

Two properties this instrument must have, both learned the hard way:
  * the threshold is -40 dBFS (0.01 linear), the same line the other lane's instrument uses, because
    a -34 dBFS line (0.02) is less sensitive and agreement on the easy part is not a test;
  * the voiced run is UNCAPPED. It walks back through consecutive voiced frames until it meets a
    quiet frame, and it says where it stopped - 'quiet' or 'window'. A run that saturates at the
    edge of the window cannot tell a 60 ms overlap from a 2.6 s madd, which is the one thing the
    field exists for.

This gate reports. It never re-cuts and never clears: the owner's ear decides.

Usage: python3 work/tools/seamcont.py 018 019 020 [--dir DIR] [--json OUT]
"""
import glob
import json
import os
import subprocess
import sys

QUIET_RMS = 0.01          # -40 dBFS, stated here and not inferred
NEAR_QUIET = 0.005        # no frame below this within NEAR_S of the boundary: continuity survives a dip
NEAR_S = 0.15
LEVEL_RATIO_MAX = 3.0     # the two side levels may differ by this factor: a decaying madd arrives
                          # attenuated on the far side (the true seam reads 2.14), so a test that demands
                          # similar levels filters out the thing it is looking for
FRAME_S = 0.1
WINDOW_S = 6.0            # how far each side is decoded; a run that reaches this edge says so


def frames(path, which):
    """100 ms RMS frames of the last or first WINDOW_S of a file, decoded to 16 kHz mono s16le."""
    n = int(16000 * WINDOW_S)
    cmd = ['ffmpeg', '-v', 'error']
    if which == 'tail':
        cmd += ['-sseof', '-%s' % WINDOW_S]
    cmd += ['-i', path, '-t', '%s' % WINDOW_S, '-f', 's16le', '-ac', '1', '-ar', '16000', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    step = int(16000 * FRAME_S) * 2
    out = []
    for i in range(0, len(raw) - step + 1, step):
        chunk = raw[i:i + step]
        s = 0
        for j in range(0, len(chunk) - 1, 2):
            v = int.from_bytes(chunk[j:j + 2], 'little', signed=True) / 32768.0
            s += v * v
        out.append((s / (len(chunk) / 2)) ** 0.5)
    return out


def voiced_run(fr, from_end):
    """Length in seconds of the continuous voiced run from the boundary side, uncapped, and where it
    stopped: 'quiet' at a quiet frame, 'window' at the edge of what was decoded."""
    seq = list(reversed(fr)) if from_end else list(fr)
    run = 0
    stopped = 'window'
    for v in seq:
        if v >= QUIET_RMS:
            run += FRAME_S
        else:
            stopped = 'quiet'
            break
    return round(run, 2), stopped


def seams_for(surah, d):
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(d, '%s*.mp3' % surah)))
    names = [n for n in names if not n.endswith('000')]
    return [(a, b) for a, b in zip(names, names[1:])]


def main():
    args = [a for a in sys.argv[1:]]
    surahs = []
    skip = set()
    i = 0
    while i < len(args):
        if args[i] == '--dir':
            skip.add(i); skip.add(i + 1); i += 2
        elif args[i] == '--json':
            skip.add(i); skip.add(i + 1); i += 2
        else:
            surahs.append(args[i]); i += 1
    d = '/tmp/w13/repo128'
    if '--dir' in sys.argv:
        d = sys.argv[sys.argv.index('--dir') + 1]
    out = {'quiet_rms': QUIET_RMS, 'quiet_dbfs': -40, 'frame_s': FRAME_S, 'window_s': WINDOW_S,
           'run_cap': None,
           'note': 'a flagged seam is a pair for the owner or for a windowed read, never a re-cut decision',
           'surahs': {}}
    for s in surahs:
        flagged, checked = [], 0
        for a, b in seams_for(s, d):
            pa, pb = os.path.join(d, a + '.mp3'), os.path.join(d, b + '.mp3')
            if not (os.path.exists(pa) and os.path.exists(pb)):
                continue
            ta, hb = frames(pa, 'tail'), frames(pb, 'head')
            checked += 1
            (run_a, stop_a), (run_b, stop_b) = voiced_run(ta, True), voiced_run(hb, False)
            near = (min(ta[-int(NEAR_S / FRAME_S):] or [1]) if ta else 1) and \
                   (min(hb[:int(NEAR_S / FRAME_S)] or [1]) if hb else 1)
            ratio = None
            if ta and hb and min(ta[-1], hb[0]) > 0:
                ratio = round(max(ta[-1], hb[0]) / min(ta[-1], hb[0]), 2)
            if run_a >= FRAME_S and run_b >= FRAME_S and near >= NEAR_QUIET and (ratio is None or ratio <= LEVEL_RATIO_MAX):
                flagged.append({'seam': '%s|%s' % (a, b), 'tail_voiced_s': run_a, 'head_voiced_s': run_b,
                                'tail_stopped': stop_a, 'head_stopped': stop_b,
                                'tail_last_rms': round(ta[-1], 4) if ta else None,
                                'head_first_rms': round(hb[0], 4) if hb else None,
                                'level_ratio': ratio, 'near_boundary_min_rms': round(near, 4),
                                'shape': 'continuous sound across the join'})
        out['surahs'][s] = {'checked': checked, 'flagged': len(flagged), 'seams': flagged}
        print('%s: %d seam(s) checked, %d flagged' % (s, checked, len(flagged)))
        for f in flagged:
            print('   %s tail %.2f s (%s), head %.2f s (%s)'
                  % (f['seam'], f['tail_voiced_s'], f['tail_stopped'], f['head_voiced_s'], f['head_stopped']))
    if '--json' in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
