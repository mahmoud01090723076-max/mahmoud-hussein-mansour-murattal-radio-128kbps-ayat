# Edge lane: surahs 005, 042, 043 (Mansour 128k)

Branch: edge-005-042-043
Base: origin/main at clone time, 2026-12-07 ~07:14 EET (main HEAD as fetched then; the repo pushed_at was 2026-12-07T05:02:38Z)
Local tip: c6fbb96bd66cde2e4964d4d7f35bcc3a54adeb7b
Push: FAILED. No GitHub credentials on this box: "fatal: could not read Username for 'https://github.com': terminal prompts disabled". This archive is the transfer route.

## What is here
- edge.bundle - git bundle of branch edge-005-042-043, excluding origin/main objects. Fetch it to get the commit exactly.
- work/edges_005.json - whole-file edge grading, surah 005, 121 rows. Fields per row: first_heard, last_heard, first_expected, last_expected, n, expected, first_cls, last_cls, verdict, dur_s, last_word_end_s, tail_gap_s, fault_candidate.
- work/edges_042_043.json - same shape over the spans_042_043 table (144 rows). Only the 54 surah-042 rows are graded; the 90 surah-043 rows are present with status "no read".
- work/struct_005_042_043.json - the four envelope/structural checks on all 265 delivered files of 005, 042 and 043.
- work/heads_042_043.json - 8 s head-window check, 34 rows graded, surah 042 only (partial; stopped on the owner directive).
- work/mainread/128/ - 175 whole-file reads (all 121 of 005, all 54 of 042). Instrument string is inside each file.
- work/tools/edgegrade.py, struct_check.py, headcheck.py - my three drivers. They import work/tools/grade_wf.py from the repo rather than re-implementing the classes, so the norm/dagger-fold/cls_edge code is the tree's own.

## Instrument
readfile.py (the tree's reader), ED=128, faster-whisper 1.2.1, model small, int8, CPU, language ar, beam 1, word_timestamps on, condition_on_previous_text off passed explicitly, vad_filter off passed explicitly, unpadded, one whole-file read per delivered file. Bytes are the delivered bytes from a main-HEAD clone, sha1_12 recorded per read.

## Per-surah status
- 005: COMPLETE (121 files read, 121 graded, structural check done)
- 042: COMPLETE (54 files read, 53 graded, 1 excluded as muqatta'at, structural check done)
- 043: PARTIAL (0 files read, 0 graded). Structural envelope check done on all 90 files; 8 s head-window check done on 0 of 90. Missing: the whole-file reads and the edge grading.
