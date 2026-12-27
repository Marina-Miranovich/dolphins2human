# Check the baseline after seeing scores

Post hoc, 2026-12-26. The original plan and verdict stand. The pooled
history improvement was 5.438 m versus a mean predictor, with 211/999
shuffles as good or better. Absolute error favors the median. The parent
reviewer suggested the following stress test after scoring and already
found a substantially smaller gain (about 0.83 m) and a reversal after
male exclusion. Use the same trials, folds and fitted history model.
Replace only the baseline with the training female-weighted lower median
of avoidance metres, defined as the first sorted observation reaching
half of total weight within 1e-10. Repeat with test males excluded. Count
females helped. Do not tune or change the verdict.
