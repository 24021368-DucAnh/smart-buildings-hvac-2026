"""Replay the isolated A repair and B's exact saved trigger interval."""

from hashlib import sha256
from pathlib import Path

from team_tools import pilot_hvac_isolation as pilot
from team_tools import run_batch as rb
from team_tools.audit_a_contract import A_SHA
from team_tools.build_kaggle_trial import policy_sources
from team_tools.dataset import digest


def idle_pi_controller(arm):
    if arm != "restore_idle_pi":
        raise ValueError(arm)
    sources, records = policy_sources("candidate_a", A_SHA)
    source = next(s for s, r in zip(sources, records, strict=True)
                  if r["path"] == "team/policy/zone_controller.py")
    opening = "            if not ahu_on:\n                if reheat_idx is not None:"
    if source.count(opening) != 1:
        raise ValueError("Ambiguous pinned VAV AHU-off branch")
    start = source.index(opening)
    end = source.index("            # Lấy setpoint", start)
    block = source[start:end]
    if "self.zone_integrals[vav_id] *= self.integral_decay" not in block:
        raise ValueError("Unexpected pinned AHU-off branch")
    source = source[:start] + source[end:]
    marker = "            self.zone_prev_temps[vav_id] = temp_k\n        return out_action"
    if source.count(marker) != 1:
        raise ValueError("Unexpected end of pinned zone loop")
    source = source.replace(marker, """            if not ahu_on:
                if reheat_idx is not None:
                    continuous[reheat_idx] = -1.0
                if damper_idx is not None:
                    continuous[damper_idx] = -1.0
""" + marker)
    scope = {"__name__": "pinned_a_idle_pi"}
    exec(compile(source, "zone_controller_idle_pi", "exec"), scope)
    return scope["ZoneController"], sha256(source.encode()).hexdigest()


def main():
    pilot.a_variant = idle_pi_controller
    pilot.PLANS["A"] = (pilot.PHOENIX, None, 0, 360, ("restore_idle_pi",))
    pilot.PLANS["B"] = (
        pilot.PHOENIX, "2023-12-01 00:00", 72, 96, ("original", "b_only"),
    )
    numeric_source_pin = rb.numeric_source_pin

    def pinned():
        return {**numeric_source_pin(), str(Path(__file__).resolve()): digest(Path(__file__))}

    rb.numeric_source_pin = pinned
    try:
        pilot.main()
    finally:
        rb.numeric_source_pin = numeric_source_pin


if __name__ == "__main__":
    main()
