# H30 · Can whistles anticipate the next logged training session?

2026-12-23. New behavioral context track. Exploratory, one group of
seven bottlenose dolphins at Oltremare over one observation day. The
[S12 dataset](https://doi.org/10.17882/109081) records trainer activities,
not who called, listened, ate or played. Test context first. No claim
about a word or an individual action. No progress check.

## What I know before scoring

I read [Screpanti et al.](https://doi.org/10.1371/journal.pone.0336419),
including their higher structured vs night rates, H29's lag result and
the SEANOE description. I inspected spreadsheet headers, timestamps,
activity runs, archive names and a few first-row counts and label fields
while checking format. No pre-start scores, time profiles or timing
comparisons inspected. There are five ordinary (ORD) runs, one PLAY
and one FFR (fish from the roof). The first ORD has no prior audio and
the post-FFR ORD continues a structured sequence. Only three isolated
starts remain. PLAY and FFR cannot support an out-of-session classifier.

## Primary forecast

* Freeze before looking at whistle outcomes. No fitting or random block
  split. Index the archive's five-minute files by actual start. Use the
  spreadsheet's activity column and nearest file within 150 seconds,
  one to one. Check counts against the whistle sheet. Report discrepancies
  and sensitivity to shifting the session start by one file either way.
  Ignore night and the disturbed 05:00–07:00 period. Daytime omissions
  are time outside *logged* activity, not verified free behavior.
* At the end of a file during a preceding daytime break, predict whether
  the next file begins ORD. Use only complete bins up to that moment.
  Require four successive break files since 07:00 or the last logged
  activity, whichever is later. Allow start spacings 295–450 s (a single
  433 s spacing occurs before the last ORD). Never treat gaps as silence.
  Only score breaks that end with a logged ORD. Do not use the session
  start or clock as a feature. Each break contributes one rank.
* Count annotated single whistles W. Score = last two files' count minus
  preceding two files' count. A rise should rank the actual pre-start
  block above earlier candidates in the same break. Rival = recent level
  alone (last two files' count). Report within-break AUC (fraction of
  earlier blocks beaten, ties half), mean across breaks, top alerts and
  all misses. Constant score gives 0.5. Show every leave-one-break-out
  mean. Also report counting W and MW once each and dropping the irregular
  restart. If a label file is empty, flag it and show sensitivity omitting
  windows containing such files. A missing file is not a zero.
* Test against all combinations of independently rotating score sequences
  within breaks, preserving the observed approach to each session but
  randomizing its alignment. One-sided tail including ties. This is a
  reference under exchangeable phase. An ordinary clock trend, human
  preparations and the fixed schedule can also align the two. Require
  mean AUC >=0.75, greater than recent level, each break above 0.5 and
  rotation p <=0.05 for a candidate. At or below 0.5 fails the rule.
  Otherwise inconclusive, also if fewer than three usable starts or an
  unresolved alignment problem. Compare the first two scheduled blocks
  with the preceding two to distinguish accompanying from preceding activity.
  No independent calendar-day confirmation is possible.

## Secondary timing check

For each context (ORD, PLAY, FFR, NIGHT and unassigned daytime) compare
all within-file W pairs at [0.5,1) seconds after offset against [0,0.5)
and [1,2) per half-second. Keep overlapping intervals in a separate bin.
Compute a reference with 999 independent uniform signed shifts of 5–30 s
per file (seed 30), rotating the entire onset train relative to offsets
modulo 300 s, excluding self matches. Report the same counts including
MW once per interval. No assigned callers, so this is a check on group
rhythm rather than a replication of H29's cross-type target. Exclude files
touching 05:00–07:00. Check counts with a second implementation.

Run `python3 -I experiments/h30_oltremare.py "$D/S12"`. Report file
coverage and time alignment. Next test is another day with independently
logged trainer arrivals and animal behavior before and after each event.

## Exploratory checks added after scoring

The frozen forecast averaged 0.507 versus 0.667 for recent level.
The final session's seven totals all align one file later, so retain
nearest time as primary and also report that alternative. Count W by
onset in its file, including labels ending fractionally after 300 s.
Report a sensitivity excluding these. The single empty file falls at
night. In a separate descriptive check, compare each of the three
complete ORD runs to the same number of immediately preceding daytime
files. Show W per file and the share of W pairs with 0–1 s gaps that
fall in the second half-second. Repeat the last alignment correction.
No forecast claim, new threshold, significance test or progress check.
