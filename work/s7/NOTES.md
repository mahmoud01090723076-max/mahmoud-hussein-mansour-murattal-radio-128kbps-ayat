# S7 pack - surahs 056-076

branch      s7-056 (local only; the box has no GitHub credentials and git push fails with
            "could not read Username for 'https://github.com'")
base commit 4f0d408  (main as cloned 07:14 EET, work/tools tree at 049413a)
local tip   dd882f7

## Paths
- work/spans_056.json   span table for 056, 97 rows, built by work/tools/write_surah.py from
                        work/raw_056.json. cc min 0.9961 (128k 0.9978, 64k 0.9961), editions
                        identical 97/97, peak_ratio min 3.21, 0 seams, 0 part-end tails, 2
                        non-sequential searches (the first file of each part, by design).
- work/raw_056.json     spans2.py raw measurements behind that table.
- work/spans2/*.jsonl   spans2 checkpoints, parts 11356943 and 11356947, both editions.
- work/mainread/128/*.json  74 whole-file reads of 056 (of 97). Instrument string on each file:
                        faster-whisper 1.2.1, small, int8, CPU, ar, beam 1, word_timestamps on,
                        condition_on_previous_text off explicit, vad_filter off explicit, unpadded.
                        3.3 s per file on one CPU.
- work/parts_manifest_s7.json    manifest filtered to parts 53-57, the parts 056-076 touch.
- work/master_rejections_s7.json gated fetch record: two truncated masters refused and refetched
                        (part 54 refno 11356947, 22,224,429 bytes decoding 1388.989 s of 1703;
                        part 55 refno 11356955, 16,064,685 bytes decoding 1004.005 s of 1797).
- work/note_s7_status.md        the same status in prose, including the normaliser's strip list.

## Per-surah status
- 056      partial: span table built, 74 of 97 files read; surplus/tailcheck/rule122 grading
           parked on the stop order. Nothing else missing.
- 057-076  not done: no span table, no reads. Masters for parts 56 (11356946) and 57 (11356974)
           are not staged either - part 56 was refused once on the byte-count truncation
           signature and had not been refetched when the stop order came. Parts 53, 54, 55 are
           staged and gated.
