"""Cac policy cua nhom, chi nap module thanh vien khi duoc su dung."""
__all__ = ["ZoneController"]


def __getattr__(name):
    if name == "ZoneController":
        from team.policy.zone_controller import ZoneController
        return ZoneController
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
