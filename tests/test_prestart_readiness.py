import unittest

import numpy as np

from team_tools.prestart_readiness import fixed_schedule_mask, prestart_mask


class PrestartMaskTests(unittest.TestCase):
    def test_full_windows_stop_before_comfort_and_skip_truncated_start(self):
        now = np.array([0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0])
        soon = np.ones_like(now)
        mask, counts = prestart_mask(now, soon, steps=3)
        np.testing.assert_array_equal(np.flatnonzero(mask), [3, 4, 5])
        self.assertEqual(counts, dict(starts=2, full_windows=1, truncated=1, flag_mismatch=0))

    def test_invalid_schedule_does_not_confuse_future_comfort_with_contiguous_window(self):
        now = np.array([0, 0, 0, 0, 1, 0, 1, 1])
        soon = np.array([0, 1, 0, 1, 1, 1, 1, 1])
        mask, counts = prestart_mask(now, soon, steps=3)
        self.assertFalse(mask.any())
        self.assertEqual(counts, dict(starts=2, full_windows=0, truncated=0, flag_mismatch=2))

    def test_shape_and_flag_validation(self):
        with self.assertRaises(ValueError):
            prestart_mask(np.array([0, 2, 1]), np.array([1, 1, 1]), steps=2)
        with self.assertRaises(ValueError):
            prestart_mask(np.array([0, 1]), np.array([1]), steps=2)

class FixedScheduleTests(unittest.TestCase):
    def test_starts_after_observed_lead_and_ignores_future_comfort(self):
        now = np.zeros(17, dtype=int)
        soon = np.r_[0, np.ones(12, dtype=int), np.zeros(4, dtype=int)]
        expected = np.arange(7, 13)
        np.testing.assert_array_equal(np.flatnonzero(fixed_schedule_mask(now, soon)), expected)
        now[10:] = 1
        np.testing.assert_array_equal(np.flatnonzero(fixed_schedule_mask(now, soon)), expected[:3])

    def test_initial_high_flag_does_not_fabricate_an_edge(self):
        now = np.zeros(15, dtype=int)
        self.assertFalse(fixed_schedule_mask(now, np.ones_like(now)).any())
