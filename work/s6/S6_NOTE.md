# S6 tables — surahs 041 and 044-055, Mansour 128k edition

Branch: s6-recut-044034-044035 (local only, no credentials here)
Commits: 3b3a17f (044034/044035 re-cut), 23962db (tables + reads)

Contents of this archive, all under work/ in the repo:
  spans_041.json spans_044..055.json   one table per surah, 632 delivered files
  surplus_*_std.json                   surplus screen on the fleet-standard read
  graded_wf_04x/05x.json               grade_wf.py output per surah
  s6_edges_*.json                      per row: first/last heard, first/last expected,
                                       n, expected, diff, verdict, class, instrument,
                                       transcript with times, surplus fields, envelope
  s6_edge.py                           the script that assembles the edge record
  spans2/                              cross-correlation checkpoints per part and edition
  mainread_std/128/                    619 whole-file reads (faster-whisper 1.2.1 small int8
                                       CPU ar beam 1 word_timestamps on vad_filter off
                                       condition_on_previous_text False)

Status per surah: 041 044 045 046 047 048 049 050 051 052 053 054 complete and graded;
055 spans built, reads 66 of 79 (transcription stopped on the owner's call).

Open rows, none a cut fault:
  044054 reader says النين for عِينٍ, seam proves nothing missing (044055 opens يدعون)
  048014 imla'i ending with an attached article
  048019 truncated opening word
  051009 two reference words fused into one heard token (عنه من -> عنهمن)
  051045 فما+استطاع استطاعوا fused; first token فمستطع

Masters (measured here, fetch_gated.py, decoded vs catalogue):
  47 11356958 1771.741/1772   48 11356960 1781.533/1782   49 11356945 1713.733/1714
  50 11356950 1792.621/1793   51 11356929 1623.661/1624   52 11356953 1740.061/1740
  53 11356943 1758.229/1758
  4 of 7 refused once as truncated and refetched; rejections in parts/master_rejections.json
