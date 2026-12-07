# S3 bundle — surah 017 and 021-025, Mansour 128 kbps build

**Branch** `s3`, base commit `4fd1853` (Mansour 128k main). Local tip `7fa6e6c`.
Seven commits, in order: `dab088c`, `700ab7e`, `83cd33d`, `68fc090`, `48b55cc`, `1b75f1f`, `7fa6e6c`.
Nothing here was pushed: this box has no GitHub credentials, so the tip exists only in the archive.

Every path below is repo-relative, under `work/`.

## What each path is

| path | what it holds |
|---|---|
| `spans_017.json` … `spans_025.json` | one span table per surah: one row per delivered file, both editions measured separately, `editions_gate`, seams, `part_end_tails`, `surah_join`, masters block |
| `raw_017.json` … `raw_025.json` | the raw two-edition rows `write_surah.py` assembled each table from |
| `surplus_017.json` … `surplus_025.json` | the surplus screen: `surplus_count`, `surplus_tokens`, `reached_last_word`, `last_speech_end_s`, `silence_after_speech_s` per file |
| `graded_wf_017.json` … `graded_wf_025.json` | edge grading under rules 110-115, with each row's token list kept (rule 110) |
| `mainread/128/<file>.json` | 566 whole-file reads, one per delivered file |
| `headwin/*.json` | the five rule-155 head windows on 022's هل-for-ألم rows, 3 s and 6 s, with timestamps |
| `spans2/part_<refno>_<ed>.jsonl` | the per-file checkpoints the span tables were built from |
| `master_rejections.json` | every truncated master transfer, ten rows |
| `masters_verified.json` | the parts cut from, with bytes, decoded duration and sha1[:12] |

## Numbers for the README

Surah 017 and 021-025 are complete: 566 of 566 files read on 128 kbps.

Structural check over the six surahs:
- 555 in-part seams, 555 of 555 inside a quiet run. Loudest boundary rms 0.0038 (017085|017086) against a 0.02 speech threshold.
- 566 of 566 files end in an unvoiced tail: minimum 0.26 s (017074), median 0.84 s, fifth percentile 0.70 s, none under 0.20 s.
- 554 of 555 seams close at zero delta; the one exception is 017072|017073 at 1 ms, inside the quiet run.
- Every file's opening word is present; 550 of 566 match their reference first word before the reader classes.

Edges, graded from `readfile.py`'s own output: first 551/566 (97.3%), last 558/566 (98.6%), both 543/566 (95.9%). Unexplained on the last word: 8 of 566, 1.41%.

Cuts: no late cut. Two rows carry a surplus and both repeat the ayah's own text (024040, 017036); neither opens on the next ayah's first word. 13 early-cut candidates, every one settled on the envelope — each ends in an unvoiced tail with no speech past where the read stopped. None is an audio defect and none was re-cut.

Reader class with a mechanism: هل for ألم in 022018, 022046, 022063, 022065, 022070, 024041, 024043, and هل for أفي in 024050. Windows hear ألم in all five 022 rows, four of them split into هل + لم. Not a lost word.

## Instrument

`faster-whisper 1.2.1, model small, int8, CPU, language ar, beam 1, word_timestamps on, vad_filter off passed explicitly, condition_on_previous_text False, unpadded, one whole-file read per delivered file.`

017's first 112 reads came from a slice-local producer with these exact settings; all 566 were then re-read through `work/tools/readfile.py`, and the grading above is from `readfile.py`'s output. 017's verdicts were unchanged by the re-read.

## Masters

Seven parts cut from, seven gated on my own measurement: 28 11356973 1803.325/1803; 29 11356967 1747.885/1748; 32 11356965 1785.685/1786; 33 11356954 1742.965/1743; 34 11356956 1802.869/1803; 35 11356951 1734.565/1735; 36 11356957 1825.368/1825.

Part 36 arrived truncated seven times on the playlist's first mirror (33.997, 788.989, 1313.989, 1773.997, 1773.997, 1713.997, 1263.997 s) and gated on the first attempt from `cdnvideobak`, the second mirror in the same master playlist: 1825.368 s, mp3 48 kHz 2 ch 128 kbps, 29,206,317 bytes.
