"""Reference scoring for one matched comparison. All times are integer ms.

Inputs are pre-screened anchors for ONE dyad, direction, day and session,
with independently verified presence and continuous annotation. The
planning simulation works with binary outcomes directly.
"""
from typing import NamedTuple


class Anchor(NamedTuple):
    start: int
    # Roster identity and recording conditions are fixed before matching.
    history: tuple
    # No other non-receiver call active just before the anchor or started
    # within the last two seconds. The control has no sender onset here.
    eligible: bool = True


def match(real, controls):
    """One shifted comparison without conditioning on future vocal activity."""
    candidates = [c for c in controls if c.eligible and c.history == real.history
                  and 60000 <= abs(c.start - real.start) <= 300000
                  and (c.start - real.start) % 1000 == 0]
    if not real.eligible or not candidates:
        return None
    return min(candidates, key=lambda c: (abs(c.start - real.start), c.start))


def score(anchor, duration, receiver, others):
    """Return overlap, delayed, pre, late, and two stricter binary outcomes.

    Exclude the index stimulus from others. Pass all later non-receiver
    onsets, even additional whistles from the same sender. The two stricter
    outcomes are used only for the exposed anchor.
    """
    if duration <= 50 or not anchor.eligible:
        raise ValueError("Unscorable anchor")
    origin = anchor.start
    rivals = [s - origin for s in others if s >= origin]
    first = min(rivals, default=float("inf"))
    times = [s - origin for s in receiver]
    overlap = [s for s in times if 50 < s < duration]
    delayed = [s for s in times if duration + 500 < s <= duration + 2000]
    return (bool(overlap), bool(delayed), any(-20000 < s <= -18500 for s in times),
            any(duration + 5000 < s <= duration + 6500 for s in times),
            any(s < first for s in overlap), any(s < first for s in delayed))
