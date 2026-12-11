"""Partial identification of departed occupants after an ambiguous R04 event.

AI-assisted. The inherited sensor signature, schedule and dispatcher are
attributed to nmindui V2 and the pressure trim to Team 3.
"""
import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


def minimum_departures(scores, remaining, moved, gray, one, two_tolerance):
    """Lower bounds shared by every admissible integer allocation of moved.

    Near an integer, accept the native single-person tolerance. In the gray
    region admit both adjacent counts. Strongly inconsistent scores abstain.
    """
    scores = np.asarray(scores)
    if not np.isfinite(scores).all():
        return None
    # Distinct from a top-k guess: only infer a person if all assignments
    # consistent with both the measured total and the signature require it.
    possible = np.arange(int(np.max(remaining)) + 1)[:, None]
    admissible = np.where(possible == 0, scores < one[0],
                          np.where(possible == 1, (scores > gray) & (scores <= one[1]),
                                   np.abs(scores - possible) <= two_tolerance))
    admissible &= possible <= remaining
    if not admissible.any(axis=0).all():
        return None
    lower = np.where(admissible, possible, possible.size).min(axis=0)
    upper = np.where(admissible, possible, -1).max(axis=0)
    if np.any(lower > upper) or lower.sum() > moved or upper.sum() < moved:
        return None
    return np.maximum(lower, moved - (upper.sum() - upper))


class Team3DepartureConsensusPolicy(Team3FlowPreservingPressurePolicy):
    name = 'team3_departure_consensus'

    def __init__(self, building_meta_data, action_spec=None, *, consensus_enabled=True):
        self.consensus_enabled = consensus_enabled
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.partial_events = 0
        self.partial_credits = 0
        self.new_releases = 0

    def _sense(self, obs):
        if not self.consensus_enabled:
            return super()._sense(obs)
        previous, older = self.count_1, self.count_2
        credited = self.stats['departures_credited']
        super()._sense(obs)
        if (self.sense_dead or self.day_off or not self.leaving or previous is None
                or older is None or previous >= older or self.count_1 == 0
                or self.stats['departures_credited'] != credited
                or self.innovation is None or self.sensitivity is None
                or len(self.samples) < self.OCC_MIN_SAMPLES):
            return
        raw = -self.innovation / (self.PERSON_W * self.sensitivity)
        signal = raw - np.median(raw)
        for group in self.members:
            if group.size >= 4:
                signal[group] = raw[group] - np.median(raw[group])
        scores = signal / np.median(self.samples)
        if 1.4826 * np.median(np.abs(scores)) > self.OCC_MAX_SPREAD:
            return
        capacity = self._capacity()
        credit = minimum_departures(scores, capacity - self.departures,
                                    int(older - previous), self.OCC_GRAY, self.OCC_ONE, self.OCC_TWO_TOLERANCE)
        if credit is None or not credit.any():
            return
        self.partial_events += 1
        self.partial_credits += int(credit.sum())
        old = self.released.copy()
        self.departures += credit
        self.released |= self.departures >= capacity
        self.new_releases += int((self.released & ~old).sum())

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), 'partial_events': self.partial_events,
                'partial_credits': self.partial_credits, 'new_releases': self.new_releases}
