"""Script chạy đo điểm đánh giá riêng cho Thành viên A.

Tự động đăng ký 'member_a' vào POLICY_MAP mà không làm bẩn file evaluate.py của BTC.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from smart_buildings.evaluate import POLICY_MAP, main
from team.policy.member_a_policy import MemberAPolicy
from team.research.nmindui_20261209 import (
    Team3EnergyCarbonOptPolicy,
    Team3HeatBalancePolicy,
)

# Đăng ký policy của Thành viên A và bộ tối ưu năng lượng/carbon trên nền R01
POLICY_MAP["member_a"] = MemberAPolicy
POLICY_MAP["thermoshift_r01"] = Team3HeatBalancePolicy
POLICY_MAP["thermoshift_opt"] = Team3EnergyCarbonOptPolicy

if __name__ == "__main__":
    main()
