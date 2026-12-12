"""R25, count-constrained departure inference on R20. AI-assisted, see R25_RESEARCH.md."""
import numpy as np

from .earned_margin import Team3EarnedMarginPolicy


def departure_credit(signal, remaining, moved, spread):
    """Credit only well-separated increments of the integer least-squares fit."""
    empty = np.zeros(len(signal), dtype=int)
    if (moved <= 0 or moved > remaining.sum() or np.any(remaining < 0)
            or not np.isfinite(signal).all() or not np.isfinite(spread)):
        return empty
    # Adding person k to zone i reduces squared error by 2*s_i - 2*k + 1.
    k = np.arange(1, min(moved, remaining.max()) + 1)[:, None]
    gains = np.where(k <= remaining, 2*signal - 2*k + 1, -np.inf)
    cutoff = np.partition(gains.ravel(), -moved)[-moved]
    if cutoff <= 0:
        return empty
    runner_up = (np.partition(gains.ravel(), -moved-1)[-moved-1]
                 if gains.size > moved else -np.inf)
    # A swap must survive opposite errors of one robust scale in both signals.
    stable = gains > max(0., runner_up) + 4*spread
    fit = np.sum(gains >= cutoff, axis=0)
    return np.where(np.abs(signal-fit) <= .5, stable.sum(axis=0), 0)


class Team3DepartureAssignmentPolicy(Team3EarnedMarginPolicy):
    name = 'team3_departure_assignment_r25'

    def __init__(self, building_meta_data, action_spec=None, *, assignment_enabled=True):
        self.assignment_enabled = assignment_enabled
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.assignment_events = self.assignment_credits = self.assignment_releases = 0

    def _sense(self, obs):
        previous, older = self.count_1, self.count_2
        credited = self.stats['departures_credited']
        super()._sense(obs)
        if (not self.assignment_enabled or self.sense_dead or self.day_off
                or not self.leaving or previous is None or older is None
                or previous >= older or not 0 < self.count_1 <= previous
                or self.stats['departures_credited'] != credited
                or self.innovation is None or self.sensitivity is None
                or len(self.samples) < self.OCC_MIN_SAMPLES):
            return
        raw = -self.innovation / (self.PERSON_W * self.sensitivity)
        signal = raw - np.median(raw)
        for group in self.members:
            if group.size >= 4:
                signal[group] = raw[group] - np.median(raw[group])
        signal /= np.median(self.samples)
        spread = 1.4826 * np.median(np.abs(signal))
        if spread > self.OCC_MAX_SPREAD:
            return
        capacity = self._capacity()
        credit = departure_credit(signal, capacity - self.departures,
                                  int(older - previous), max(.1, spread))
        if not credit.any():
            return
        self.assignment_events += 1
        self.assignment_credits += int(credit.sum())
        self.departures += credit
        self.stats['departures_credited'] += int(credit.sum())
        new = (self.departures >= capacity) & ~self.released
        self.assignment_releases += int(new.sum())
        self.released |= new

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), 'assignment_events': self.assignment_events,
                'assignment_credits': self.assignment_credits,
                'assignment_releases': self.assignment_releases}
