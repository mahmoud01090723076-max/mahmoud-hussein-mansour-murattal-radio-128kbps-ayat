# S7 (056-076) status at 07:30, 7 Dec 2026

Worker: S7 slice, surahs 056-076, 664 delivered files, 128k edition (64k is a re-encode of the
same cut; both editions were measured in the span pass and are identical to the sample in 97 of 97
files of 056).

## Done
- 128k clone at main (049413a tool tree), sparse: 664 mp3 of 056-076. 64k clone same, 664 mp3.
- Masters gated for parts 53, 54, 55 (refno 11356943, 11356947, 11356955): decoded 1758.229 s /
  1702.885 s / 1797.469 s against catalogue 1758 / 1703 / 1797.
- Two truncated masters refused and refetched, both recorded in work/master_rejections_s7.json:
  part 54 came down at 22,224,429 bytes (byte-count truncation signature, refused before decode,
  an earlier copy decoded 1388.989 s of 1703); part 55 at 16,064,685 bytes decoding 1004.005 s of
  1797. Parts 56 (11356946) and 57 (11356974) are NOT yet staged - part 56 was refused once on the
  byte-count signature and had not been refetched when the stop order came.
- span table for 056: work/spans_056.json, 97 rows, cc min 0.9961 (128k 0.9978, 64k 0.9961),
  editions identical 97/97, peak_ratio min 3.21, 0 seams, 0 part-end tails, 2 non-sequential
  searches (the first file of each part, by design).
- whole-file reads, instrument faster-whisper 1.2.1 / small / int8 / CPU / ar / beam 1 /
  word_timestamps on / condition_on_previous_text off explicit / vad_filter off explicit /
  unpadded: 74 of 97 files of 056 in work/mainread/128. 3.3 s per file on one CPU.
- reference work/tools/quran-uthmani.txt sha256 bf4f57b968d03f4131c070b1e285da9be0e0a108a21c910e872801ca273312c8

## Not done
- span tables for 057-076 (not started).
- surplus/tailcheck/rule122/grading for 056: parked on the owner's stop order.
- normaliser used: the tree's norm() - converts U+0670 dagger alef to alef, strips harakat and
  tatweel, strips everything outside U+0621-U+064A (so punctuation and the recogniser's marks go),
  folds alef maqsura to ya and ta marbuta to ha. norm_nodag() drops the dagger alef for the
  basmala comparison only.
