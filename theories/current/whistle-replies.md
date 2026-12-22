---
id: T02
title: Whistle replies, does one dolphin's whistle predict the next dolphin to whistle?
needs: A reply forecast that beats each dolphin's own whistle rate and a within-session time-shift null, on sessions not used to choose the window.
---
# T02 · Whistle replies

**Stage:** [REPLY](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. This is the first listener question. Tested once on OpenWhistle test sessions (H6, 2026-12-21): supported by the plan's rule, a small gain over session base rates that rests on two pairs of signature types; see [Result 2026-12-21](#result-2026-12-21).

## The question

After dolphin A makes its signature whistle, is the next signature whistle within a short window more often from a particular dolphin B than you would expect from how often B whistles in that session anyway?

## Data

Labeled OpenWhistle whistles with their times within a session ([S01](../../SOURCES.md#s01)). Check first whether the exported metadata keeps session and onset times; if not, record that gap here.

## A test that could fail

- **Unit:** an opportunity is a signature whistle by A with complete annotation coverage for the following window.
- **Prediction:** for each A, name the most likely next caller and the lag, chosen on development sessions only.
- **Comparison:** (1) each dolphin's base rate in that same session, (2) shuffled caller labels within the session that keep the timing, (3) the whole sequence shifted against itself by a random offset.
- **Rival explanation:** two dolphins that whistle a lot at the same times of day will look like they reply to each other. The within-session nulls are there for this.
- **Coverage:** missing labels are not silence. Use only stretches where the annotators marked every whistle.
- **Would count against:** the forecast is no better than the base rate on held-out sessions.

## Result 2026-12-21

**Verdict: supported, by the plan's rule.** On the 62 held-out OpenWhistle test sessions ([S01](../../SOURCES.md#s01)), when one signature whistle was followed within 2 s by a different signature type, the transition model gave the actual next type +0.280 bits more log-likelihood per opportunity than session base rates (117 opportunities in 38 sessions; session bootstrap 95% interval +0.092 to +0.477). That is above every one of 1,000 within-session label shuffles (null median −0.165, 97.5th percentile −0.089). Against the stricter base of type shares within ±60 s of the first whistle, the gain shrinks to +0.148 bits (+0.021 to +0.281). All three of the plan's conditions for support hold.

In plain terms: which other signature whistle comes next is somewhat predictable from the one before, beyond who is active in that session and in that minute. But the gain comes from two pairs of types (Neo then Dana, Nana then Yosefa); without them the other reply opportunities lose on average. This is a timing pattern among labeled whistle types, not evidence that one dolphin answered another.

Plan, written and committed before any whistle sequence was looked at: [h6-whistle-replies-plan.md](../../experiments/h6-whistle-replies-plan.md). Script: [h6_whistle_replies.py](../../experiments/h6_whistle_replies.py) (about 2 s, deterministic). Data: `labels.csv` of the OpenWhistle classification (unbalanced) export, revision 1026daf811, the seven signature types only. Unit: an opportunity, a labeled signature whistle A whose next labeled signature whistle B in the same session starts no later than A's end plus W. Sessions are the unit of uncertainty. Lifts were fit on train only; validation only chose W; test was scored once.

### Counts

| Split | Sessions | Signature whistles | Opportunities W=2 (self-repeats) | W=5 | W=10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 145 | 5,338 | 2,463 (1,906) | 3,155 (2,391) | 3,613 (2,708) |
| validation | 54 | 1,143 | 442 (334) | 608 (451) | 712 (525) |
| test | 62 | 1,143 | 465 (348) | 612 (463) | 720 (539) |

Every session has at least one signature whistle. No two signature rows share session, onset and offset. Validation and test have identical counts per type (the published split appears to balance them), but different sessions. About three quarters of opportunities are self-repeats (B = A).

### Choosing W on validation

| W (s) | Validation opportunities | Gain (a), bits | Reply opportunities | Gain (b), bits |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 442 | +0.449 | 108 | **+0.229** |
| 5 | 608 | +0.408 | 157 | +0.181 |
| 10 | 712 | +0.373 | 187 | +0.155 |

W = 2 s was chosen.

### Test, scored once (W = 2 s)

| Score | Opportunities | Sessions | Mean gain, bits | Session bootstrap 95% | Shuffle null median | Null 97.5th | Percentile below |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| (a) all, M1 vs M0 | 465 | 47 | +0.456 | +0.317 to +0.620 | | | |
| **(b) replies, M1 vs M0** | 117 | 38 | **+0.280** | **+0.092 to +0.477** | −0.165 | −0.089 | 100.0 |
| (b) replies, M0′ × lift′ vs M0′ (stricter) | 117 | 38 | +0.148 | +0.021 to +0.281 | | | |
| (b) replies, M0′ × session lift vs M0′ | 117 | | +0.173 | | | | |

Sensitivity, not part of the verdict: test (b) is +0.273 bits at W = 5 s (149 opportunities, +0.136 to +0.405) and +0.251 at W = 10 s (181, +0.126 to +0.384). Leaving one test session out keeps (b) between +0.236 (without Exp_14_Jan_2020_0945am) and +0.314; it never reaches 0. 22 of the 38 sessions with reply opportunities have a positive mean gain.

The shuffle null sits below zero because the fitted lifts are wrong for random pairings; the null shows that the lifts carry real ordering information, not that a zero gain would be chance.

### Strongest train lifts (W = 2 s)

| A then B | Observed | Expected from session base rates | Lift (add-1) |
| --- | ---: | ---: | ---: |
| Nana then Yosefa | 41 | 23.0 | 1.75 |
| Neo then Dana | 46 | 28.8 | 1.58 |
| Dana then Neo | 32 | 22.2 | 1.43 |
| Neo then Nana | 2 | 37.8 | 0.08 |
| Luna then Shy | 1 | 19.4 | 0.10 |
| Nana then Luna | 8 | 53.4 | 0.17 |

Every type repeats itself more than base rates predict (self lifts 1.54 for Luna to 4.39 for Shy). Most other pairs have lifts well below 1: within 2 s, a different type follows less often than base rates say, so much of the model's skill is knowing which types rarely follow which.

### Where the test gain comes from (reply pairs, test)

| A then B | Test count | Expected under M0 | Train lift | Summed gain, bits |
| --- | ---: | ---: | ---: | ---: |
| Neo then Dana | 16 | 6.0 | 1.58 | +23.6 |
| Nana then Yosefa | 10 | 2.3 | 1.75 | +19.9 |
| Luna then Nikita | 15 | 5.4 | 0.48 | +9.6 |
| Dana then Neo | 10 | 7.7 | 1.43 | +3.5 |
| Nikita then Luna | 12 | 10.2 | 0.53 | +2.1 |
| Neo then Nana | 3 | 4.0 | 0.08 | −7.2 |
| Neo then Luna | 4 | 7.8 | 0.22 | −4.1 |
| Nana then Luna | 2 | 5.9 | 0.17 | −3.0 |

The total is +32.7 bits over 117 opportunities. Neo then Dana and Nana then Yosefa together give +43.5 bits; the other 91 reply opportunities sum to −10.8 bits (−0.118 per opportunity, a post hoc breakdown). Both pairs also run the other way at above-base rates on train (Dana then Neo 1.43, Yosefa then Nana 1.22). In 26 of the 117 test reply opportunities, B starts before A ends, so these are often overlapping whistles, not turns.

### Counterexamples

- Neo then Nana happened 3 times in test although train made it nearly forbidden (lift 0.08), costing 7.2 bits; Neo then Luna and Nana then Luna also cost more than 3 bits each.
- 16 of 38 test sessions have a negative mean gain, for example Exp_16_Dec_2019_1345pm (4 reply opportunities, −0.70 bits each) and Exp_10_Mar_2020_0845am (2, −1.44).
- Luna then Nikita gains 9.6 bits though its lift is below 1: in the six-way renormalization, Luna's other lifts are lower still. The gain says "not the others" more than "Nikita in particular".

### Annotation density (descriptive)

| Split | Set | Gaps | Median gap (s) | 90th pct (s) | ≤ 2 s | ≤ 10 s | Whistles per session (median) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| train | all labeled | 5,703 | 3.1 | 107 | 41.6% | 68.9% | 33 |
| test | all labeled | 1,191 | 3.8 | 153 | 38.0% | 66.2% | 14 |
| test | signature | 1,081 | 4.1 | 167 | 36.3% | 65.5% | 10 |

Gaps are onset to next onset of labeled whistles within a session. Labels come in tight clusters separated by minutes of nothing labeled, in sessions of about 55 minutes.

### Limits

- **Label coverage is the strongest limit.** A median 10 labeled signature whistles per test session in about 55 minutes cannot be every whistle. "Next labeled" is not "next whistle": a whistle between A and B may be unlabeled, and annotators may have labeled clusters selectively (for example, clear exchanges, or whistles they could tell apart). This test could not restrict itself to fully annotated stretches, as the track's design asks, because OpenWhistle does not say which stretches are complete.
- **A signature type is a label, not a verified caller.** If Neo's and Dana's whistles (or Nana's and Yosefa's) are sometimes confused, a self-repeat would look like a reply. The two pairs that carry the result run both ways, which fits confusion, an exchange, or two animals that stay close and whistle together.
- **Association, not reply.** Two dolphins that swim together may whistle within seconds of each other without either responding. The ±60 s base removes minute-scale co-activity but not second-scale closeness. One hydrophone cannot show who heard what. A timing pattern alone passes no check from the reply stage onward.
- **Not run:** the track's whole-sequence time-shift null, and any check on a second population.

### Next test

Shift one type's whole whistle sequence against the others within each session (keeping its own bout timing) and ask whether Neo then Dana and Nana then Yosefa within 2 s survive; then check whether those two pairs are confusable by contour (OpenWhistle f0 tracks) and whether they are animals known to associate (Dolphin Reef records, via the stewards).
