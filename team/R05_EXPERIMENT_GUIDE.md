# Đối chứng R04 và R05 trên DEV-SMALL

**Trạng thái R05: NOT RUN.** R05 thử chấm fan cost theo pressure sau trim
trước khi xếp hạng candidate và so với OFF. Đối chứng là R04 chạy lại trên
cùng revision, manifest và môi trường với R05. R04 đã audit ở thí nghiệm trước
là bằng chứng lịch sử. [Thiết kế R05](../docs/superpowers/specs/2026-12-10-r05-post-trim-ranking-design.md).

## Chạy từ root repo

Dùng Python 3.12 trong môi trường của dự án đã có dependencies. Full run yêu
cầu commit sạch đối với source và manifest dùng tính benchmark. Chọn một
`--experiment-prefix` chưa tồn tại cho mỗi lần chạy.

```powershell
# Test policy/runner cục bộ, không rollout.
.\.venv\Scripts\python.exe -m pytest -q tests/test_r05_post_trim_ranking.py tests/test_nmindui_r05_runner.py

# Kiểm tra wiring và diagnostics bằng 288 bước mỗi arm.
.\.venv\Scripts\python.exe -m team_tools.run_nmindui_r05 --steps 288 --experiment-prefix r05-preflight-01

# Benchmark toàn bộ 5 ca, thực hiện khi người chạy chủ động bắt đầu.
.\.venv\Scripts\python.exe -m team_tools.run_nmindui_r05 --steps 8640 --experiment-prefix r05-full-01 --timeout-seconds 1800 --max-wall-seconds 14400
```

Runner dùng một worker và một thread, tối đa 1.800 giây mỗi arm, 14.400 giây
toàn lượt, không retry. Preflight chạy ba ca đầu của roster.
`--scenario BUILDING/WEATHER` dùng để chẩn đoán riêng một cặp trong roster.
Preflight, một cặp 8.640 bước và run thiếu arm đều không có mean DEV-SMALL.
Thư mục kết quả là `artifacts/nmindui-pressure/<prefix>/`. Nếu lỗi, giữ folder
và dùng prefix khác ở lượt sau. Khi chạy trên Kaggle, dùng notebook nghiên cứu
R05 và payload đã pin của chính notebook.

## Đọc hồ sơ

- `driver.json` và `index.json` ghi roster/arm, snapshot source, runtime,
  các hash và trạng thái mỗi lượt. Baseline là `team3_flow_pressure_r04`,
  candidate là `team3_post_trim_rank_r05`, helper là `team.evaluate_nmindui_r05`.
- `report.json` ghi loss từng cặp, component comfort/cost/carbon, chênh lệch,
  meter của simulator nếu có, wall và process CPU. Mean toàn bộ yêu cầu đúng
  mười arm và 8.640 bước đã kiểm.
- `rank_evaluations` đếm các quyết định R05 so lại fan cost giữa cùng các
  candidate. `rank_changed` đếm khi winner gồm cả OFF thay đổi và `off_to_on`
  đếm phần chuyển OFF sang ON. `rank_change_activation` yêu cầu ít nhất một
  `rank_changed` dương phía R05. Gate activation trim kế thừa từ runner cũng
  được giữ.
- Báo `ELIGIBLE_FOR_REVIEW` khi tất cả gate đạt, gồm giảm relative mean loss
  ít nhất 0,1%, mỗi ca total-loss regression tối đa `1e-7`, weighted comfort
  increase tối đa `1e-6`, provenance khớp và đủ hai gate activation.
  Guard đã ghi nhận hoặc gate trượt dẫn đến `KEEP_R04`. Lượt lỗi hoặc thiếu bộ
  thì mean là null. Báo cáo đủ bằng chứng dùng cho review kỹ thuật của nhóm.

`contract_reset_precondition` trong các receipt kế thừa chỉ đến
`tests/test_nmindui_pressure_trim.py` cho hợp đồng reset của R04. Khi review
R05, ghi bằng chứng riêng theo đúng revision cho
`tests/test_r05_post_trim_ranking.py` (flag-off, reset, ranking và all-zone
flow) và `tests/test_nmindui_r05_runner.py` (wrapper, hash và gate). Lưu SHA
đã review và kết quả thực chạy. Hai suite R05 vẫn **NOT RUN** lúc bàn giao.
Thí nghiệm này dùng DEV-SMALL. Phê duyệt phát hành, submit Kaggle và kết quả
leaderboard cần bằng chứng riêng.

R05 dùng scorer/evaluator của [starter kit Apache-2.0](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5),
dispatch kế thừa từ [nmindui V2](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497)
và pressure trim R04 của nhóm. Các adapter, fixture và hướng dẫn R05 có hỗ trợ
Codex. Giờ công từng người chưa được cung cấp.
