# S1 — surahs 006, 007, 008, 009

Slice of the Mansour edge pass. 128 kbps edition. 578 delivered files: 006 166, 007 207, 008 76, 009 129.

## State

| surah | files | span table | reads | surplus | edge grade |
|---|---|---|---|---|---|
| 006 | 166 | work/spans_006.json | 166 | work/surplus_006.json | work/graded_wf_006.json |
| 007 | 207 | work/spans_007.json | 207 | work/surplus_007.json | work/graded_wf_007.json |
| 008 | 76 | work/spans_008.json | 76 | work/surplus_008.json | work/graded_wf_008.json |
| 009 | 129 | NOT WRITTEN | 126 of 129 | — | — |

009's reads were in progress when the owner's directive to stop grading arrived. No table exists for 009 and none is claimed.

## Instrument

Every read: `faster-whisper 1.2.1, model small, int8, CPU, language ar, beam 1, word_timestamps on, condition_on_previous_text off passed explicitly, vad_filter off passed explicitly, no_speech_threshold and log_prob_threshold at their defaults, unpadded, one whole-file read per delivered file.`

006's 166 reads were produced by `work/s1/read128.py` (same settings, shape A); 007's and 008's by `work/tools/readfile.py` (shape B). Both shapes load through `work/tools/readfmt.py`. Measured throughput on this box: 3.6x realtime, one CPU.

Reference: `work/tools/quran-uthmani.txt`, sha256 `bf4f57b968d03f4131c070b1e285da9be0e0a108a21c910e872801ca273312c8`, 1,370,878 bytes, 77,881 words, 9,414 of them carrying a dagger alef (U+0670).

## Grading standard

Adopted verbatim from the Minshawi build, README rules 110-115, as already written into this repo's README. Word comparison folds U+0670 to alef; the basmala-strip comparison drops it entirely, because the reference writes الرحمن with a superscript alef and the four-token test otherwise stops matching.

## Results

| surah | first word | last word | both | unexplained last |
|---|---|---|---|---|
| 006 | 165/166 (99.4%) | 163/166 (98.2%) | 162/166 (97.6%) | 3 (1.81%) |
| 007 | 203/207 (98.1%) | 204/207 (98.6%) | 201/207 (97.1%) | 3 (1.45%) |
| 008 | 75/76 (98.7%) | 76/76 (100.0%) | 75/76 (98.7%) | 0 |

Every unexplained row is settled by evidence, not by class:
- 006006, 006093: surplus شكرا لكم sitting on unvoiced time (rms 0.0055 and 0.0030 against 0.0979 on real speech), the ayah's last word present in the read. Read fault, not audio.
- 007101: surplus مرحباً at 0.06 s, rms 0.0227, against الكافرين at rms 0.1100. The decay of the ayah's own last word. Read fault.
- 006158, 007153, 008017, 008042: reads that collapsed, each with 0.66-1.25 s of silence after the read stopped. Rule 115, not a cut.
- 007001, 007019, 007022, 007049 (first word): 007001 is the muqatta'at الم; the other three are the ayah's own first word split across two heard tokens (joined ratios 0.86, 0.93, and about 0.72 with the recogniser doubling the article's ال).

No audio defect was found anywhere in S1. Nothing was re-cut and nothing re-measured.

## Masters

Gated by `work/tools/fetch_gated.py`, decoded duration measured here with ffmpeg on the cached file:

| part | refno | ayahs | catalogue s | decoded s |
|---|---|---|---|---|
| 13 | 11356908 | 005:116-006:73 | 1665 | 1664.557 |
| 14 | 11356923 | 006:74-006:144 | 1782 | 1781.989 |
| 15 | 11356910 | 006:145-007:53 | 1770 | 1769.941 |
| 16 | 11356930 | 007:54-007:145 | 1789 | 1788.493 |
| 17 | 11356932 | 007:146-008:14 | 1715 | 1715.437 |
| 18 | 11356909 | 008:15-009:16 | 1741 | 1740.613 |
| 19 | 11356913 | 009:17-009:80 | 1674 | 1674.325 |
| 20 | 11356966 | 009:81-010:21 | 1793 | 1792.549 |

All eight within 0.51 s of catalogue. Five of the eight arrived truncated on first transfer and only the duration gate saw it: 16 at 1574.005, 17 at 1553.989 then 434.005, 18 at 134.005 then 1004.005 then 1559.005, 19 at 944.005 then 1488.997. Rejections in `work/master_rejections.json`.

## Span tables

006: 166 rows, cc min 0.9978 (128k 0.9999, 64k 0.9978), identical 166/166, 0 seam exceptions, 2 part_end_tails.
007: 207 rows, cc min 0.9971 (128k 0.9998, 64k 0.9971), identical 207/207, 0 seam exceptions, 2 part_end_tails.
008: 76 rows, cc min 0.9982 (128k 0.9999, 64k 0.9982), identical 76/76, 0 seam exceptions, 1 part_end_tail.
The 64 kbps edition is a re-encode of the same cut, not an independent cut, and the editions_identical gate passes in all 449 rows.
