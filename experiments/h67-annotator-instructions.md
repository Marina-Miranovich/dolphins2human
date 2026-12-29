# H67 annotator instructions

Serve the gold folder (outside repo) and open the tool:

```sh
cd $H67_DIR && cp /path/to/experiments/h67-annotate.html . && \
  python3 -m http.server 8765
# open http://localhost:8765/h67-annotate.html, Load manifest
```

Rules (both annotators, independently, blind):
1. Mark **every** whistle: drag onset→offset on the spectrogram,
   listen to confirm. Overlapping whistles get separate marks.
2. Type: signature/NSW type only if confident; else `unknown`.
   Never force a type. Tick `uncertain` for doubtful events
   (excluded from gate, counted).
3. Stratum per segment: `overlap` if whistles overlap for much of
   the segment, `quiet` if little/no whistling, else `mid`.
   This confirms true overlap/quiet minutes for the H60 quotas.
4. Do not look at detector proposals, the other annotator's marks,
   or segment year/hydrophone/stratum-proxy before finishing.
5. Export JSON with your annotator id; adjudication compares the
   two exports in the diff view and resolves disagreements by
   joint listening; adjudicated file is the gold set.

Effort estimate: 2.02 h audio, 639 short segments, expected ~300-500 events at
147-309 detections/h (H65/H66). At 1-2 min per audio-minute
(listen + mark + type), 2-4 h per annotator plus segment-switching overhead for a first pass,
plus ~1 h adjudication. Training/calibration on 10 expert-labeled
clips first: ~30 min. Total ~6-11 person-hours, vs H65 estimate
16-32 (that assumed 4-8x realtime; tool + segment units cut it).
Uncertainty: overlap-dense segments may run 3x realtime; budget
a full day per annotator worst case.
