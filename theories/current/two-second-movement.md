---
id: T-62
title: Can other dolphins' sounds help predict how actively a dolphin moves next?
needs: Independent days and receivers, continuous motion and sound with known filter timing, verified emitters and observations of shared events.
---
# T-62 · Can sounds predict the next two seconds of movement?

**First test, 2026-12-26.** [F62](../failed/F62-two-second-movement.md)
tested one female during two encounters with males. The best prediction in
both encounters was to carry her current activity level forward. Adding
the males' sound measurements to a movement model increased its average
error by 29%. The result is specific to this model, female and time scale.

**Open question.** Can a sound improve prediction on new animals and days
once the receiver's recent movement and the group's situation are known?
Use continuous observations with verified callers and aligned video or
activity logs. Check that each input can be computed using only signals
up to prediction time. Separate whole days and animals before fitting.
Keep the carry-forward baseline, score missing coverage separately, and
account for external events that can change both sound and movement.
A successful forecast would still need independent evidence of causation.

[Source](../../SOURCES.md#s15) · [Plan](../../experiments/two-second-movement-plan.md) ·
[Reproduce](../../experiments/README.md#two-second-movement)
