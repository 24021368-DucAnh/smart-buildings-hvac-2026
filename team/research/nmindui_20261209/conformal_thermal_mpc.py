"""R41: Online Huber-RLS + Contextual Hedge + Adaptive Quantile MPC.

Team 3, AI-assisted. Inherits R30/R28C/R26C/R20/R04/nmindui V2 (Apache-2.0)
without modifying any frozen upstream or M50 module. Replaces blind global
closing with per-AHU thermodynamic-value coasting and extends optimal-start
Scenario MPC to cooling/mixed-mode pre-conditioning using online learned
state-action thermal residuals and directional quantiles updated by pinball loss. The legacy class name is
retained. No exchangeability or finite-sample conformal guarantee is assumed.
"""

import math
import re

import numpy as np

from .heated_release import Team3HeatedReleasePolicy


def extract_zone_graph(zone_map, nz, zones):
    """Extract row-normalized neighbor weights and exterior exposure from zone_map."""
    if nz <= 1:
        return np.eye(nz), np.ones(nz, dtype=float)
    uniform = np.full((nz, nz), 1.0 / (nz - 1), dtype=float)
    np.fill_diagonal(uniform, 0.0)
    fallback_ext = np.full(nz, 0.25, dtype=float)
    if zone_map is None:
        return uniform, fallback_ext
    try:
        grid = np.asarray(zone_map)
        if grid.ndim != 2 or grid.size > 6_000_000:
            return uniform, fallback_ext
        interior = grid == 0
        rows, cols = grid.shape
        label = np.zeros((rows, cols), dtype=np.int32)
        sizes = []
        for start in np.flatnonzero(interior.ravel()):
            r0, c0 = divmod(int(start), cols)
            if label[r0, c0]:
                continue
            tag = len(sizes) + 1
            label[r0, c0] = tag
            stack = [(r0, c0)]
            count = 0
            while stack:
                r, c = stack.pop()
                count += 1
                for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                    if 0 <= rr < rows and 0 <= cc < cols and interior[rr, cc] and not label[rr, cc]:
                        label[rr, cc] = tag
                        stack.append((rr, cc))
            sizes.append(count)
        if len(sizes) != nz:
            return uniform, fallback_ext
        tag_to_zone = np.full(nz + 1, -1, dtype=np.int32)
        for i, zone in enumerate(zones):
            found = re.search(r"(\d+)$", str(zone))
            number = int(found.group(1)) if found else (i + 1)
            if 1 <= number <= nz:
                tag_to_zone[number] = i
        if np.any(tag_to_zone[1:] < 0):
            return uniform, fallback_ext
        zgrid = tag_to_zone[label]
        padded = np.full((rows + 4, cols + 4), -1, dtype=np.int32)
        padded[2:-2, 2:-2] = zgrid
        center = padded[2:-2, 2:-2]
        valid = center >= 0
        adj = np.zeros((nz, nz), dtype=float)
        ext = np.zeros(nz, dtype=float)
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            n1 = padded[2 + dr:rows + 2 + dr, 2 + dc:cols + 2 + dc]
            n2 = padded[2 + 2 * dr:rows + 2 + 2 * dr, 2 + 2 * dc:cols + 2 + 2 * dc]
            # Direct neighbor or separated by a 1-cell interior partition wall
            direct = valid & (n1 >= 0) & (n1 != center)
            if np.any(direct):
                np.add.at(adj, (center[direct], n1[direct]), 1.0)
            across = valid & (n1 < 0) & (n2 >= 0) & (n2 != center)
            if np.any(across):
                np.add.at(adj, (center[across], n2[across]), 1.0)
            # Exterior boundary: wall on step 1 and no different interior zone on step 2
            outer = valid & (n1 < 0) & ((n2 < 0) | (n2 == center))
            if np.any(outer):
                np.add.at(ext, center[outer], 1.0)
        adj = 0.5 * (adj + adj.T)
        np.fill_diagonal(adj, 0.0)
        row_sum = adj.sum(axis=1)
        weights = np.where(
            row_sum[:, None] > 0.0,
            np.divide(adj, row_sum[:, None], out=np.zeros_like(adj), where=row_sum[:, None] > 0.0),
            uniform,
        )
        total_b = ext + row_sum
        exposure = np.where(total_b > 0.0, ext / np.maximum(total_b, 1.0), fallback_ext)
        return weights, np.clip(exposure, 0.0, 1.0)
    except Exception:
        return uniform, fallback_ext


class OnlineConformalThermalLearner:
    """Strictly causal per-zone Huber-RLS + Contextual Hedge + Pinball Quantile learner.

    Learns the 1-step residual y_t = T_t - p_{t-1} as a state-action basis
    function so the same model can be rolled forward inside multi-step MPC
    without advancing online learner state.
    """

    DIM = 6
    HUBER_DELTA = 0.08
    FORGET = 0.998
    P_CAP = 25.0
    THETA_CAP = 1.5
    RESIDUAL_CAP = 0.6
    HEDGE_DECAY = 0.985
    HEDGE_ETA = 12.0
    TRANSIENT_K = 0.08
    QUANTILE_ALPHA = 0.90
    QUANTILE_LR = 0.015
    Q_INIT = 0.03
    Q_MIN = 0.015
    Q_MAX = 0.45
    MIN_TRANSITIONS = 48
    SCORE_WARMUP = 96

    def __init__(self, nz, neighbor_weights, ext_exposure, *,
                 lam=FORGET, huber_delta=HUBER_DELTA):
        self.nz = int(nz)
        self.W = np.asarray(neighbor_weights, dtype=float)
        self.ext_exposure = np.asarray(ext_exposure, dtype=float)
        self.lam = float(lam)
        self.huber_delta = float(huber_delta)
        if not 0. < self.lam <= 1. or not self.huber_delta > 0.:
            raise ValueError("invalid forgetting factor or Huber scale")
        self.reset()

    def reset(self):
        self.theta = np.zeros((self.nz, self.DIM), dtype=float)
        self.P = np.broadcast_to(np.eye(self.DIM), (self.nz, self.DIM, self.DIM)).copy()
        # Context 0: steady (|p - T| <= TRANSIENT_K), Context 1: transient
        self.hedge_loss = np.zeros((self.nz, 2, 2), dtype=float)
        self.q_plus = np.full(self.nz, self.Q_INIT, dtype=float)
        self.q_minus = np.full(self.nz, self.Q_INIT, dtype=float)
        self.pending = None
        self.transitions = 0
        self.invalid_steps = 0
        # Causal prequential diagnostics (scored strictly before update)
        self.n_scored = 0
        self.abs_err_physics = 0.0
        self.abs_err_rls = 0.0
        self.abs_err_mix = 0.0
        self.sq_err_physics = 0.0
        self.sq_err_rls = 0.0
        self.sq_err_mix = 0.0
        self.trans_n = 0
        self.trans_abs_physics = 0.0
        self.trans_abs_mix = 0.0
        self.interval_hits = 0
        self.cov_plus_hits = 0
        self.cov_minus_hits = 0

    def _ml_weight(self, zones, ctx):
        loss_phys = self.hedge_loss[zones, ctx, 0]
        loss_rls = self.hedge_loss[zones, ctx, 1]
        diff = np.clip(self.HEDGE_ETA * (loss_rls - loss_phys), -30.0, 30.0)
        return 1.0 / (1.0 + np.exp(diff))

    @staticmethod
    def build_features(temp, physics, outside, nbr_temp, g_norm, q_active):
        ones = np.ones_like(temp, dtype=float)
        f1 = np.clip(physics - temp, -2.0, 2.0)
        f2 = np.clip((outside - temp) / 15.0, -2.0, 2.0)
        f3 = np.clip((nbr_temp - temp) / 5.0, -2.0, 2.0)
        f4 = np.clip(g_norm, 0.0, 1.0)
        f5 = np.where(q_active > 1.0, 1.0, 0.0)
        return np.stack((ones, f1, f2, f3, f4, f5), axis=-1)

    def clear_pending(self):
        self.pending = None

    def observe_and_stage(self, reading, physics_pred, outside_zone, g_norm, q_active):
        """At step t: first score & update from t-1 using reading_t, then stage t."""
        if not (np.isfinite(reading).all() and np.isfinite(physics_pred).all()
                and np.isfinite(outside_zone).all() and np.isfinite(g_norm).all()
                and np.isfinite(q_active).all()):
            self.pending = None
            self.invalid_steps += 1
            return

        if self.pending is not None:
            prev_p, prev_x, prev_ctx, prev_rls, prev_mix = self.pending
            # Evaluate the full error, including rare jumps. Robustness belongs in fitting.
            y = reading - prev_p
            zones = np.arange(self.nz)

            # 1. Prequential out-of-sample scoring BEFORE any parameter update
            if self.transitions >= self.SCORE_WARMUP:
                err_p = np.abs(y)
                err_r = np.abs(y - prev_rls)
                err_m = np.abs(y - prev_mix)
                self.n_scored += self.nz
                self.abs_err_physics += float(err_p.sum())
                self.abs_err_rls += float(err_r.sum())
                self.abs_err_mix += float(err_m.sum())
                self.sq_err_physics += float(np.sum(y * y))
                self.sq_err_rls += float(np.sum((y - prev_rls) ** 2))
                self.sq_err_mix += float(np.sum((y - prev_mix) ** 2))
                trans = prev_ctx == 1
                if np.any(trans):
                    self.trans_n += int(trans.sum())
                    self.trans_abs_physics += float(err_p[trans].sum())
                    self.trans_abs_mix += float(err_m[trans].sum())
                e_mix = y - prev_mix
                self.interval_hits += int(np.sum((e_mix <= self.q_plus) & (-e_mix <= self.q_minus)))
                self.cov_plus_hits += int(np.sum(e_mix <= self.q_plus))
                self.cov_minus_hits += int(np.sum(-e_mix <= self.q_minus))

            # 2. Contextual Hedge update (0 = physics, 1 = Huber-RLS)
            c_phys = np.minimum(np.abs(y), 0.5)
            c_rls = np.minimum(np.abs(y - prev_rls), 0.5)
            self.hedge_loss[zones, prev_ctx, 0] = (
                self.HEDGE_DECAY * self.hedge_loss[zones, prev_ctx, 0] + c_phys
            )
            self.hedge_loss[zones, prev_ctx, 1] = (
                self.HEDGE_DECAY * self.hedge_loss[zones, prev_ctx, 1] + c_rls
            )

            # 3. Online Pinball-Loss Directional Quantile update on combined error
            e_mix = y - prev_mix
            miss_plus = (e_mix > self.q_plus).astype(float)
            miss_minus = (-e_mix > self.q_minus).astype(float)
            self.q_plus = np.clip(
                self.q_plus + self.QUANTILE_LR * (miss_plus - (1.0 - self.QUANTILE_ALPHA)),
                self.Q_MIN, self.Q_MAX,
            )
            self.q_minus = np.clip(
                self.q_minus + self.QUANTILE_LR * (miss_minus - (1.0 - self.QUANTILE_ALPHA)),
                self.Q_MIN, self.Q_MAX,
            )

            # 4. Online Huber-reweighted forgetting-factor RLS (Sherman-Morrison)
            if self.lam < 1.0:
                diag_max = np.max(np.diagonal(self.P, axis1=1, axis2=2), axis=1)
                grow = diag_max < self.P_CAP
                if np.any(grow):
                    self.P[grow] /= self.lam
            u = (self.P @ prev_x[..., None])[..., 0]
            e_rls = y - np.sum(self.theta * prev_x, axis=1)
            inv_w = np.maximum(1.0, np.abs(e_rls) / self.huber_delta)
            denom = inv_w + np.sum(prev_x * u, axis=1)
            gain = u / np.maximum(denom, 1e-12)[:, None]
            self.theta = np.clip(
                self.theta + gain * e_rls[:, None], -self.THETA_CAP, self.THETA_CAP
            )
            self.P -= gain[:, :, None] * u[:, None, :]
            self.transitions += 1

        # Stage current features and predictions for the next sensor reading
        nbr_temp = self.W @ reading
        x_now = self.build_features(reading, physics_pred, outside_zone, nbr_temp, g_norm, q_active)
        ctx_now = (np.abs(physics_pred - reading) > self.TRANSIENT_K).astype(int)
        pred_rls = np.clip(np.sum(self.theta * x_now, axis=1), -self.RESIDUAL_CAP, self.RESIDUAL_CAP)
        w_ml = self._ml_weight(np.arange(self.nz), ctx_now)
        pred_mix = w_ml * pred_rls if self.transitions >= self.MIN_TRANSITIONS else np.zeros(self.nz)
        self.pending = (physics_pred.copy(), x_now, ctx_now, pred_rls, pred_mix)

    def predict_residual(self, group, temp, physics, outside, g_norm, q_active, full_temp=None):
        """Predict ML residual correction for 1D (Z,) or 2D (B, Z) MPC states."""
        if self.transitions < self.MIN_TRANSITIONS:
            return np.zeros_like(temp, dtype=float)
        group = np.asarray(group, dtype=int)
        w_gg = self.W[np.ix_(group, group)]
        if full_temp is not None:
            other_mask = np.ones(self.nz, dtype=bool)
            other_mask[group] = False
            if np.any(other_mask):
                w_go = self.W[np.ix_(group, other_mask)]
                other_contrib = w_go @ full_temp[other_mask]
            else:
                other_contrib = np.zeros(len(group), dtype=float)
            nbr_temp = temp @ w_gg.T + other_contrib
        else:
            row_sum = w_gg.sum(axis=1)
            nbr_temp = np.divide(temp @ w_gg.T, row_sum, out=temp.astype(float).copy(), where=row_sum>0)
        out_arr = np.broadcast_to(outside, temp.shape)
        x = self.build_features(temp, physics, out_arr, nbr_temp, g_norm, q_active)
        r_rls = np.clip(np.sum(x * self.theta[group], axis=-1), -self.RESIDUAL_CAP, self.RESIDUAL_CAP)
        ctx = (np.abs(physics - temp) > self.TRANSIENT_K).astype(int)
        if ctx.ndim == 1:
            w_ml = self._ml_weight(group, ctx)
        else:
            w_ml = self._ml_weight(group[None, :], ctx)
        return w_ml * r_rls

    def envelope_leak_rate(self, group, gain, coupling, mass_rate):
        """Estimate effective per-step overnight thermal leakage rate for each zone."""
        group = np.asarray(group, dtype=int)
        # Base physical air-to-slab equilibration coupled with exterior perimeter exposure
        air_slab_share = (gain * coupling) / (1.0 + gain * coupling)
        base_rate = 0.004 + 0.008 * self.ext_exposure[group] + 0.15 * mass_rate * air_slab_share
        if self.transitions >= self.MIN_TRANSITIONS:
            # Feature 2 is (T_out - T) / 15: positive theta[:, 2] indicates faster ambient pull
            learned_pull = np.maximum(0.0, self.theta[group, 2] / 15.0)
            w_steady = self._ml_weight(group, np.zeros(len(group), dtype=int))
            return np.clip(base_rate + 0.5 * w_steady * learned_pull, 0.002, 0.04)
        return np.clip(base_rate, 0.002, 0.04)

    def metrics(self):
        n = max(self.n_scored, 1)
        tn = max(self.trans_n, 1)
        return {
            "ml_transitions": int(self.transitions),
            "ml_invalid_steps": int(self.invalid_steps),
            "ml_scored_zone_steps": int(self.n_scored),
            "ml_mae_physics_K": self.abs_err_physics / n if self.n_scored else 0.0,
            "ml_mae_rls_K": self.abs_err_rls / n if self.n_scored else 0.0,
            "ml_mae_mix_K": self.abs_err_mix / n if self.n_scored else 0.0,
            "ml_rmse_physics_K": math.sqrt(self.sq_err_physics / n) if self.n_scored else 0.0,
            "ml_rmse_rls_K": math.sqrt(self.sq_err_rls / n) if self.n_scored else 0.0,
            "ml_rmse_mix_K": math.sqrt(self.sq_err_mix / n) if self.n_scored else 0.0,
            "ml_transient_zone_steps": int(self.trans_n),
            "ml_transient_mae_physics_K": self.trans_abs_physics / tn if self.trans_n else 0.0,
            "ml_transient_mae_mix_K": self.trans_abs_mix / tn if self.trans_n else 0.0,
            "ml_interval_coverage": self.interval_hits / n if self.n_scored else 0.0,
            "ml_cov_plus": self.cov_plus_hits / n if self.n_scored else 0.0,
            "ml_cov_minus": self.cov_minus_hits / n if self.n_scored else 0.0,
            "ml_mean_q_plus_K": float(np.mean(self.q_plus)),
            "ml_mean_q_minus_K": float(np.mean(self.q_minus)),
            "ml_mean_damping_beta": float(np.mean(self.theta[:, 1])),
        }


class Team3ConformalThermalMPCPolicy(Team3HeatedReleasePolicy):
    """R41: Online Huber-RLS + Hedge + Adaptive Quantile unified service-boundary MPC."""

    name = "team3_conformal_mpc_r41"
    PRECOOL_MIN_WARMUP = 48
    HEATING_ML_WARMUP = 288

    def __init__(
        self,
        meta,
        action_spec=None,
        *,
        ml_enabled=True,
        precool_mpc_enabled=True,
        coast_close_enabled=True,
        heating_ml_rollout=False,
    ):
        self.ml_enabled = bool(ml_enabled)
        self.precool_mpc_enabled = bool(precool_mpc_enabled)
        self.coast_close_enabled = bool(coast_close_enabled)
        self.heating_ml_rollout = bool(heating_ml_rollout)
        super().__init__(meta, action_spec)
        # ServiceCycle sets this flag *after* calling the inherited reset.
        self.closing_enabled = False

    def reset(self):
        super().reset()
        self.closing_enabled = False
        weights, exposure = extract_zone_graph(self.meta.get("zone_map"), self.nz, self.zones)
        self.learner = OnlineConformalThermalLearner(self.nz, weights, exposure)
        self.steps_to_open = 0
        self.cool_started = set()
        self.close_prev_minute = None
        self.at_closing_step = False
        self.last_estimate = None
        self.precool_checks = 0
        self.precool_deferred = 0
        self.coast_checks = 0
        self.coast_closed_ahus = 0
        self.coast_kept_ahus = 0

    def _update_learner(self, obs, estimate):
        if not self.ml_enabled:
            return
        if (self.seen is None or not self.applied or not np.isfinite(obs[self.temp_col]).all()
                or any(c is None or not np.isfinite(obs[c]) for c in self.outside_col)):
            self.learner.clear_pending()
            self.learner.invalid_steps += int(bool(self.applied))
            return
        outside_ahu = np.array([
            self._kelvin(obs[c], "outside_air_temperature_sensor", 290.0) if c is not None else 290.0
            for c in self.outside_col
        ])
        outside_zone = outside_ahu[self.zone_ahu] if len(outside_ahu) else np.full(self.nz, 290.0)
        max_flow = np.full(self.nz, 2.0)
        known = self.flow_col >= 0
        if np.any(known):
            listed = obs[self.flow_col[known]]
            max_flow[known] = np.where(np.isfinite(listed) & (listed > 0.01) & (listed < 100.0), listed, 2.0)
        g_max = self.AIR_WK * max_flow
        g_last, _, q_last, _, _ = self.applied[-1]
        g_norm = g_last / np.maximum(g_max, 1.0)
        self.learner.observe_and_stage(self.seen, estimate, outside_zone, g_norm, q_last)

    def _check_closing_boundary(self, obs, hour, now, engaged):
        previous, self.close_prev_minute = self.close_prev_minute, None
        self.at_closing_step = False
        if (not np.isfinite(obs[self.temp_col]).all()
                or self.water_col is None or not np.isfinite(obs[self.water_col])
                or any(c is None or not np.isfinite(obs[c]) for c in self.outside_col)):
            return
        if ("evening_start_hour" not in self.meta
                or self.now_col is None or obs[self.now_col] != 1
                or not now or not engaged or not np.isfinite(hour)):
            return
        sin = self.col.get("hod_sin_000")
        cos = self.col.get("hod_cos_000")
        soon = self.col.get("comfort_mode_soon")
        if sin is None or cos is None or soon is None:
            return
        if not abs(np.hypot(obs[sin], obs[cos]) - 1.0) < 1e-4:
            return
        minute = hour * 60.0
        self.close_prev_minute = minute
        if (previous is not None and abs(minute - previous - 5.0) < 0.001
                and abs(self.day_end * 60.0 - minute - 5.0) < 0.001
                and obs[soon] == 0):
            self.at_closing_step = True

    def _targets(self, obs, estimate, hour, day):
        # Strictly causal learner update before any policy decision
        self._update_learner(obs, estimate)
        self.last_estimate = estimate.copy() if np.isfinite(estimate).all() else None
        targets = super()._targets(obs, estimate, hour, day)
        low, high, now, engaged = targets
        self._check_closing_boundary(obs, hour, now, engaged)
        self.steps_to_open = 0
        if now or not engaged:
            self.cool_started.clear()
        elif (self.precool_mpc_enabled and self.now_col is not None and obs[self.now_col] == 0
              and self.count_col is not None and obs[self.count_col] == 0
              and day is not None and "hod_sin_000" in self.col and "hod_cos_000" in self.col
              and self.water_col is not None and np.isfinite(obs[self.water_col])
              and np.isfinite(obs[self.temp_col]).all()):
            self.valid_outdoor = {
                a for a, col in enumerate(self.outside_col)
                if col is not None and np.isfinite(obs[col])
            }
            self.steps_to_open = max(0, round(self._hours_to_start(hour, day) * 12.0))
        return targets

    def _predict_ml(self, group, temp, mass, load, plan, outside, max_flow, use_ml):
        phys = self._predict(group, temp, mass, load, plan)
        if not use_ml:
            return phys
        g_norm = plan["conductance"] / np.maximum(self.AIR_WK * max_flow, 1.0)
        resid = self.learner.predict_residual(
            group, temp, phys, outside, g_norm, plan["coil"], full_temp=self.last_estimate
        )
        return phys + resid

    def _schedule(self, group, temp, low, high, load, mass, outside, water, max_flow, base):
        if not (self.ml_enabled and self.heating_ml_rollout
                and self.learner.transitions >= self.HEATING_ML_WARMUP):
            return super()._schedule(group, temp, low, high, load, mass, outside, water, max_flow, base)
        n = self.start_steps
        noise = np.maximum(self.noise[group], self.learner.q_minus[group])
        margin = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA * self.noise[group],
                         self.BASE_MARGIN, self.MAX_MARGIN)
        goal, ceiling = self.comfort[0] + margin, self.comfort[1] - margin
        if (outside >= self.comfort[0] or water < self.DISCHARGE_LIMIT
                or np.any(temp > ceiling) or np.any(goal >= ceiling)):
            return None
        lead = np.maximum(self.LEAD_MIN_HOURS, self.LEAD_BASE_HOURS
                          + self.LEAD_HOURS_PER_K * np.maximum(goal - temp, 0.0))
        slack = np.maximum(0, n + 3 - np.ceil(12 * lead).astype(int))
        if not slack.any():
            return None
        delays = np.unique(np.stack([np.zeros_like(slack), np.full_like(slack, slack.min()),
                                     slack // 2, slack]), axis=0)
        first = [base]
        for delay in delays[1:]:
            hold = delay > 0
            relaxed = np.where(hold, np.minimum(low, self.comfort[0] - self.SETBACK_COLD), low)
            first.append(self._base_plan(group, temp, relaxed, high, load, mass, outside,
                                         water, max_flow, not hold.all()))
        gain, tie = self.gain[group], self.coupling[group]
        stress = noise * (1.0 / gain + tie)
        scenarios = np.stack([load, load - stress])
        demand = np.repeat(scenarios, len(delays), axis=0)
        delays = np.tile(delays, (2, 1))
        state = np.broadcast_to(temp, delays.shape)
        slab = np.broadcast_to(mass, delays.shape).copy()
        flow = np.broadcast_to(self.last_flow[group], delays.shape)
        controls = np.ones((len(delays), 5))
        controls[:, 3] = 0.0
        energy = np.zeros(len(delays))
        feasible = np.ones(len(delays), dtype=bool)
        forecast_water = min(water, self.HOT_WATER_ACTIVE)
        other = self._other_pump(group, water)
        opening = n + 3
        for t in range(opening + self.RECOVERY_STEPS):
            if t == 1:
                water = forecast_water
                other = self._other_pump(group, water)
            if t == opening:
                demand += self.mode_step[group]
            if t == 0:
                plan = {key: np.asarray([a[key] for a in first] * 2)
                        for key in base if key != "miss"}
                pump = np.any(plan["coil"] > 1.0, axis=1) | other[2]
                plan["coil"][~pump] = 0.0
                controls[:, 4] = plan["run"]
            else:
                ramp = np.minimum(goal, state + (goal - state) / max(1, n - t))
                waiting = delays > t
                lo_t = np.where(waiting, np.minimum(ramp, self.comfort[0] - self.SETBACK_COLD), ramp)
                controls[:, 4] = ~waiting.all(axis=1)
                need = (lo_t - state) / gain + tie * (lo_t - slab) - demand
                fraction = need / (self.AIR_WK * max_flow * np.maximum(self.DISCHARGE_LIMIT - lo_t, 0.5))
                ratio = np.clip(fraction.max(axis=1), 0.0, 1.0) ** 2
                p = np.maximum(self.PRESSURE_FLOOR, self.DESIGN_PRESSURE * ratio)
                controls[:, 0] = np.log(p / self.PRESSURE_FLOOR) / np.log(self.DESIGN_PRESSURE / self.PRESSURE_FLOOR)
                plan = self._stage(group, state, slab, demand, lo_t, ceiling, outside,
                                   water, max_flow, flow, controls, other)
            back = (state * flow).sum(axis=1) / np.maximum(flow.sum(axis=1), 1e-9)
            energy += self._energy(plan, back, outside, water, other)
            state = self._predict_ml(group, state, slab, demand, plan, outside, max_flow, True)
            slab += self.MASS_RATE * (state - slab)
            flow = np.where(controls[:, 4, None] > 0, plan["conductance"] / self.AIR_WK, flow)
            if t >= n - 1:
                gap = self._gap(state, goal, ceiling).reshape(2, -1, len(group))
                feasible &= np.all(gap <= gap[:, :1] + 1e-8, axis=2).ravel()
                if not feasible.reshape(2, -1).all(axis=0)[1:].any():
                    return None
        cost = energy.reshape(2, -1)
        for values, scale in ((state, 1.0 / gain), (slab, tie / self.MASS_RATE)):
            values = values.reshape(2, -1, len(group))
            cost += (np.maximum(values[:, :1] - values, 0.0) * scale).sum(axis=2)
        regret = np.max(cost - cost[:, :1], axis=0)
        valid = feasible.reshape(2, -1).all(axis=0) & np.isfinite(regret)
        best = np.argmin(np.where(valid, regret, np.inf))
        if valid[best] and regret[best] < -1e-6:
            return delays[best] > 0, first[best]
        return None

    def _cool_schedule(self, group, temp, low, high, load, mass, outside, water, max_flow, base):
        """Scenario MPC for pre-cooling / non-reheat optimal startup."""
        opening = self.steps_to_open
        if opening < 2 or opening > 36:
            return None
        use_ml = self.ml_enabled and self.learner.transitions >= self.PRECOOL_MIN_WARMUP
        sigma = (np.maximum(self.noise[group], self.learner.q_plus[group])
                 if use_ml else self.noise[group])
        margin = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA * sigma,
                         self.BASE_MARGIN, self.MAX_MARGIN)
        goal, ceiling = self.comfort[0] + margin, self.comfort[1] - margin
        if np.any(goal >= ceiling) or np.any(temp < goal - 0.5):
            return None
        # Keep at least 1 active pre-cooling step before opening if any zone exceeds ceiling
        max_delay = opening - 1 if np.any(temp > ceiling) else opening
        if max_delay < 1:
            return None
        delay_vals = np.unique(np.array([0, 1, max(1, max_delay // 2), max_delay], dtype=int))
        if len(delay_vals) < 2:
            return None
        off_plan = self._base_plan(group, temp, low, high, load, mass, outside, water, max_flow, False)
        first = [base] + [off_plan] * (len(delay_vals) - 1)

        gain, tie = self.gain[group], self.coupling[group]
        stress_hot = sigma * (1.0 / gain + tie)
        scenarios = np.stack([load, load + stress_hot])
        demand = np.repeat(scenarios, len(delay_vals), axis=0)
        delays = np.tile(delay_vals, 2)
        shape = (len(delays), len(group))
        state = np.broadcast_to(temp, shape)
        slab = np.broadcast_to(mass, shape).copy()
        flow = np.broadcast_to(self.last_flow[group], shape)
        controls = np.zeros((len(delays), 5))
        # Cooling setpoint at 285 K (controls[:,1]=0) or economizer recirc depending on outdoor
        controls[:, 1] = 0.0
        controls[:, 2] = 0.0 if outside < float(np.min(ceiling)) - 0.5 else 1.0
        energy = np.zeros(len(delays))
        feasible = np.ones(len(delays), dtype=bool)
        other = self._other_pump(group, water)

        for t in range(opening + self.RECOVERY_STEPS):
            if t == opening:
                demand += self.mode_step[group]
            if t == 0:
                plan = {key: np.asarray([a[key] for a in first] * 2)
                        for key in base if key != "miss"}
                pump = np.any(plan["coil"] > 1.0, axis=1) | other[2]
                plan["coil"][~pump] = 0.0
                controls[:, 4] = plan["run"]
            else:
                waiting = delays > t
                controls[:, 4] = ~waiting
                steps_left = max(1, opening - t)
                ramp_hi = np.maximum(ceiling, state - np.maximum(state - ceiling, 0.0) / steps_left)
                hi_t = np.where(waiting[:, None], self.comfort[1] + self.SETBACK_WARM, ramp_hi)
                lo_t = np.where(waiting[:, None], self.comfort[0] - self.SETBACK_COLD, goal)
                # Size static pressure for peak cooling airflow needed this step
                supply_est = min(285.0, outside if controls[0, 2] == 0.0 else float(np.mean(temp)))
                need_cool = np.maximum(0.0, (state - hi_t) / gain + demand + tie * (slab - hi_t))
                frac = need_cool / (self.AIR_WK * max_flow * np.maximum(hi_t - supply_est, 0.5))
                ratio = np.clip(frac.max(axis=1), 0.0, 1.0) ** 2
                p = np.maximum(self.PRESSURE_FLOOR, self.DESIGN_PRESSURE * ratio)
                controls[:, 0] = np.log(p / self.PRESSURE_FLOOR) / np.log(self.DESIGN_PRESSURE / self.PRESSURE_FLOOR)
                plan = self._stage(group, state, slab, demand, lo_t, hi_t, outside,
                                   water, max_flow, flow, controls, other)
            back = (state * flow).sum(axis=1) / np.maximum(flow.sum(axis=1), 1e-9)
            energy += self._energy(plan, back, outside, water, other)
            state = self._predict_ml(group, state, slab, demand, plan, outside, max_flow, use_ml)
            slab += self.MASS_RATE * (state - slab)
            flow = np.where(controls[:, 4, None] > 0, plan["conductance"] / self.AIR_WK, flow)
            if t >= opening - 1:
                gap = self._gap(state, goal, ceiling).reshape(2, -1, len(group))
                feasible &= np.all(gap <= gap[:, :1] + 1e-8, axis=2).ravel()
                if not feasible.reshape(2, -1).all(axis=0)[1:].any():
                    return None

        # Price terminal warmer air/slab heat debt at chiller electrical equivalent
        cost = energy.reshape(2, -1)
        cool_fuel = self.ELECTRIC_WEIGHT / self.COOLING_COP
        for values, scale in ((state, 1.0 / gain), (slab, tie / self.MASS_RATE)):
            values = values.reshape(2, -1, len(group))
            cost += (np.maximum(values - values[:, :1], 0.0) * scale * cool_fuel).sum(axis=2)
        regret = np.max(cost - cost[:, :1], axis=0)
        valid = feasible.reshape(2, -1).all(axis=0) & np.isfinite(regret)
        best = int(np.argmin(np.where(valid, regret, np.inf)))
        if valid[best] and regret[best] < -1e-6 and delay_vals[best] > 0:
            return off_plan
        return None

    def _should_coast_close(self, group, temp, low, high, load, mass, outside, water, max_flow, trimmed):
        """Thermodynamic net-value test: coast OFF at closing iff immediate energy > overnight value."""
        other = self._other_pump(group, water)
        weights = self.last_flow[group]
        back = np.array([float(np.sum(weights * temp) / max(np.sum(weights), 1e-9))])
        plan_batch = {k: np.asarray([v]) for k, v in trimmed.items() if k != "miss"}
        e_on = float(self._energy(plan_batch, back, outside, water, other)[0])
        if not math.isfinite(e_on) or e_on <= 0.0:
            return False

        off_plan = self._base_plan(group, temp, low, high, load, mass, outside, water, max_flow, False)
        use_ml = self.ml_enabled and self.learner.transitions >= self.PRECOOL_MIN_WARMUP
        t_on = self._predict_ml(group, temp, mass, load, trimmed, outside, max_flow, use_ml)
        t_off = self._predict_ml(group, temp, mass, load, off_plan, outside, max_flow, use_ml)
        m_on = mass + self.MASS_RATE * (t_on - mass)
        m_off = mass + self.MASS_RATE * (t_off - mass)

        gain, tie = self.gain[group], self.coupling[group]
        # Overnight retention discounted over night gap using physics + learned exterior leak rate
        night_hours = (24.0 - self.day_end + self.day_start) % 24.0
        night_steps = max(12.0, night_hours * 12.0)
        # Both arms share the same geometry. Only a trained learner adds learned pull.
        leak_rate = self.learner.envelope_leak_rate(group, gain, tie, self.MASS_RATE)
        gamma_night = np.exp(-night_steps * leak_rate)

        # Stored useful thermal energy difference (W-steps): air + slab
        q_plus = self.learner.q_plus[group] if use_ml else self.noise[group]
        heat_stored = (
            np.maximum(t_on - t_off, 0.0) / gain
            + (tie / self.MASS_RATE) * np.maximum(m_on - m_off, 0.0)
        )
        cool_stored = (
            np.maximum(t_off - t_on, 0.0) / gain
            + (tie / self.MASS_RATE) * np.maximum(m_off - m_on, 0.0)
        )
        need_heat = (trimmed["coil"] > 1.0) | (outside < self.comfort[0])
        need_cool = (outside > self.comfort[0]) | (t_off + q_plus > self.comfort[1] - self.BASE_MARGIN)
        cool_price = self.ELECTRIC_WEIGHT / self.COOLING_COP
        v_stored = (
            gamma_night * (
                np.where(need_heat, heat_stored, 0.0)
                + np.where(need_cool, cool_stored * cool_price, 0.0)
            )
        )
        net_delta = -e_on + float(np.sum(v_stored))
        return net_delta < -1e-6

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args = (group, temp, low, high, load, mass, outside, water, max_flow)
        key = int(group[0])
        # Pre-cooling / non-reheat optimal-start MPC before day_start
        if (self.precool_mpc_enabled and self.steps_to_open > 1
                and key not in self.cool_started and self.zone_ahu[key] in self.valid_outdoor):
            base = self._base_plan(*args, engaged)
            if base["run"] and not np.any(base["coil"] > 1.0):
                self.precool_checks += 1
                deferred_plan = self._cool_schedule(*args, base)
                if deferred_plan is not None:
                    self.precool_deferred += 1
                    return deferred_plan
                self.cool_started.add(key)

        trimmed = super()._dispatch(*args, engaged)

        # Per-AHU thermodynamic-value coast-to-close at verified closing step
        if (self.coast_close_enabled and self.at_closing_step and trimmed["run"]
                and np.isfinite(temp).all() and np.isfinite(outside)
                and np.isfinite(water)):
            self.coast_checks += 1
            if self._should_coast_close(*args, trimmed):
                self.coast_closed_ahus += 1
                return self._base_plan(*args, False)
            self.coast_kept_ahus += 1
        return trimmed

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            **self.learner.metrics(),
            "precool_checks": self.precool_checks,
            "precool_deferred_ahu_steps": self.precool_deferred,
            "coast_checks": self.coast_checks,
            "coast_closed_ahus": self.coast_closed_ahus,
            "coast_kept_ahus": self.coast_kept_ahus,
        }


class Team3ConformalThermalPhysicsPolicy(Team3ConformalThermalMPCPolicy):
    """Non-ML physics ablation of R41 (identical MPC & coast equations, ml_enabled=False)."""

    name = "team3_conformal_mpc_r41_noml"

    def __init__(self, meta, action_spec=None, **kwargs):
        kwargs["ml_enabled"] = False
        super().__init__(meta, action_spec, **kwargs)
