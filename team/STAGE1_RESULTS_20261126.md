# B02 — A Stage1 benchmark và tiếp nhận bàn giao, 26/11/2026

**VERIFIED: 5/5 ca × 8640 bước**, exact DEV-SMALL. Hai ca cũ tái dùng, ba ca mới chạy một worker/thread. B05/B06 OFF, holdout đóng. Đây là local control benchmark, không là điểm Kaggle.

| Scenario | PID-water | A cũ | A Stage1 | Delta Stage1 − A cũ |
|---|---:|---:|---:|---:|
| building_train_1/fairbanks_1 | 0.30178389 | 0.14705493 | 0.09816342 | -0.04889151 |
| building_train_2/denver_8 | 0.04130806 | 0.04384493 | 0.03992696 | -0.00391797 |
| building_train_4/phoenix_8 | 0.03024052 | 0.03108700 | 0.02850137 | -0.00258563 |
| building_train_5/atlanta_6 | 0.03035139 | 0.02184355 | 0.03122664 | +0.00938309 |
| building_train_7/singapore_6 | 0.03480091 | 0.02688770 | 0.02696714 | +0.00007944 |
| **Mean** | **0.08769696** | **0.05414362** | **0.04495711** | **-0.00918652** |

Stage1 giảm mean **16.97%** so với A cũ, **48.74%** so với PID-water; thắng lần lượt 3/5 và 4/5. Worst case vẫn Fairbanks: 0.09816342, so A cũ 0.14705493.

## Quyết định và giới hạn

Giữ A Stage1 là ứng viên ưu tiên nghiên cứu, chưa coi là Base cuối/G1 đã duyệt. Atlanta tăng loss khoảng 42.96% so A cũ; cả ba thành phần đều xấu hơn. Singapore tăng nhẹ khoảng 0.30% so A cũ. Không chọn policy theo building ID hoặc che các ca regression.

Bỏ Fairbanks để chẩn đoán: mean bốn ca còn lại Stage1 **0.03165553**, A cũ **0.03091579**, Stage1 kém **2.39%**. Đây là sensitivity hậu nghiệm, không thay score suite năm ca. Fairbanks đóng góp lớn hơn toàn bộ cải thiện ròng; kết quả chưa chứng minh transfer rộng hoặc thứ hạng Kaggle.

PI, damper staging và preconditioning cùng đổi qua các commit A, nên chưa quy lỗi Atlanta cho một cơ chế. Ablation tách cơ chế **NOT RUN**; cần A rà trước khi chốt release. Copy action, flag-off identity và reset PI trên cùng instance vẫn là việc của A/composer. Không có phê duyệt người thật được suy ra từ tests.

Ngưỡng 2%/3-of-5 trong đề án nhận bổ sung giữa lượt chạy: chỉ ghi nhận làm guardrails tương lai, không giả là preregistration cho lượt này.

## Comfort, năng lượng và carbon

Bảng là đóng góp trung bình vào loss/step từ **official normalized totals**; không phải degree-hours, kWh hoặc kgCO2. Chỉ các ca reward âm trong báo cáo này mới cộng các đóng góp dương thành loss như bảng.

| Policy | Comfort | Energy cost | Carbon |
|---|---:|---:|---:|
| stage1 | 0.02829482 | 0.00789022 | 0.00877206 |
| old_a | 0.03888255 | 0.00732661 | 0.00793446 |
| pid_water | 0.03975415 | 0.02082395 | 0.02711885 |

Source reward dùng `R = (wP*P − wE*E − wC*C)/(wP+wE+wC)`; P là productivity regret có dấu âm. Score mỗi ca `L=abs(total_reward/8640)`, mean là trung bình đều năm L. Verifier kiểm tổng thành phần khớp reward, không đảo dấu P hai lần. Comfort cải thiện không đồng nghĩa năng lượng/carbon đều giảm; JSON có từng ca.

## Nguồn và kiểm chứng

- Numerical Base `6fb101e6932ba4c106c8d0d289ac8fe55a29abef`; A Stage1 `e2c9ae5ae73917d55e37964726393e22ceb8e040`. A cũ `3dd6b3a`; các protected core contents tương đương. Producer HEAD riêng 6fb/553 được giữ nguyên.
- Official [starter-kit](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5), Apache-2.0; simulator/reward/evaluator/LICENSE/NOTICE không đổi. A policy kế thừa từ Git nhóm, không suy AI usage của A.
- `stage1_benchmark.py` tái dùng assembler/scorer B02, kiểm canonical config và weather file, effective bootstrap/ref/loader, environment/platform/hash seed/thread, summary binding và đúng membership. Baseline/hai ca cũ được bind với Git JSON đã công bố; legacy hashes vẫn có mức bằng chứng thấp hơn producer-bound, không nâng cấp ngược lịch sử.
- Code mới/tests/report B do Codex hỗ trợ; review AI độc lập chỉ là kỹ thuật. Person-hours chưa có worklog. Hai notebook/JSON checkpoint cũ giữ nguyên; không có notebook mới, push/PR/merge hoặc Kaggle action trong đợt này.

## Tiếp nhận từ phiên AI khác

Đã đọc đề án export user cung cấp thay cho Page thiếu quyền. Nhận có chọn lọc readiness commit local `a530376`: script, tests và receipt lịch sử giữ bytes, sửa kế hoạch riêng để khớp hướng FIXED → RULE → forecast có điều kiện. Không copy toàn bộ tri thức/branch khác.

- B05: tái hiện đúng 110 cửa sổ/660 bước và 3400 AHU-step OFF ở hai continuous min. Đây là độ phủ lệnh PID-water, chưa là B05 gain/capability. [Kế hoạch](B05_PLAN.md), [audit](HANDOFF_AUDIT_20261126.json).
- B04: weather feature tăng MAE ở cả hai validation buildings dù giảm RMSE, nên loại. Replay số liệu weather/lag khớp; Ridge và corpus gốc không thay. 8113 lượt nhảy >5 K và 12 sự kiện chỉ xác nhận mô tả/phase, **B01 physical plausibility còn mở**.
- C/Safe: ảnh user mới ghi Safe PID-water V2 và A Stage1 V2 Notebook Running. Link/ID/code match/score vẫn UNVERIFIED. 0.41179 là TransferPolicy khác. [Status evidence](submission/STATUS_20261126.json).

## Thời gian, tests và tái hiện

Ba full mới: wall sum **1895.702s**, CPU **0.501285 core-hours**. Driver wall **1897.272s**, dưới budget 2400s. Hai full cũ reuse: 978.927s, 0.261940 CPU core-hours; không tính lại là compute mới.

Một Denver attempt trước bị turn interruption: không có summary, CPU/steps hoàn thành UNKNOWN. Raw receipt được giữ nguyên cùng sidecar/registry INTERRUPTED; không cộng điểm hoặc giả CPU. Weather recheck 3.530s wall/3.203s CPU; readiness 1.914s/1.891s CPU. Lag replay không đo CPU riêng. Tests wall tách khỏi evaluator; test CPU NOT MEASURED.

- Full suite: **234 tests +34 subtests passed**, 15 dependency warnings, 104.64s.
- Fresh clone không generated/corpus, HEAD553 + overlay bốn source/test files mới: **53 passed**, 1.71s. Reuse installed Python; clean dependency install NOT RUN.
- B04 targeted 19 tests pass. Negative partial suite exit2, không xuất mean. Strict complete assembly exit0. Review ba provenance gaps được sửa bằng TDD và full suite đạt.

Lệnh thực chạy:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m team_tools.prestart_readiness data/generated/trajectories/b03-corpus-20261123-02 --output artifacts/B05-readiness-reaudit-20261126-01.json
.\.venv\Scripts\python.exe -m team_tools.stage1_benchmark --stage1-index artifacts/stage1-complete-index-20261126.json --baseline-index artifacts/devsmall_complete_index_20261126.json --output artifacts/stage1-assembled-20261126-01.json
```

Các output trên đã tồn tại; tái hiện chọn tên mới. [Kế hoạch/PowerShell chạy đúng Stage1](STAGE1_BENCHMARK_PLAN.md) giải thích injection; `team.evaluate_a` mặc định vẫn A cũ. Raw run dirs/indexes/logs/model/corpus ở local, không có trong Git public.

## Việc kế tiếp

A xem Atlanta bằng ablation PI/preconditioning có ngân sách riêng và sửa contract gaps; C cung cấp URL/version/submission ID/status/score và kiểm plant continuous; B giữ benchmark/splits và chỉ thử B05 khi tổ hợp lệnh được xác minh. B05/B06 OFF, holdout đóng. DEV-FULL, Stage1 generated-dev, B05 closed-loop, human G1 và authenticated Kaggle score đều NOT RUN/UNVERIFIED.

## Files thực sự thêm/sửa trong đợt tiếp nhận

| Nhóm | Files | Thay đổi |
|---|---|---|
| B02 | `team_tools/stage1_benchmark.py`, `tests/test_stage1_benchmark.py` | Mới, AI-assisted; verify composite source và paired assembly; không viết lại evaluator |
| B05 offline | `team_tools/prestart_readiness.py`, `tests/test_prestart_readiness.py`, `team/B05_READINESS.json` | Tiếp nhận nguyên bytes từ a530376; receipt lịch sử giữ SHA nền6fb |
| Kế hoạch | `team/B05_PLAN.md`, `team/STAGE1_BENCHMARK_PLAN.md` | Sửa thứ tự/giới hạn quyết định B05; ghi ledger, ngân sách và PowerShell |
| Bằng chứng | `team/HANDOFF_AUDIT_20261126.json`, `team/STAGE1_RESULTS_20261126.md/json`, `team/submission/STATUS_20261126.json` | Mới, số tái hiện thật, scope và trạng thái chưa xác minh |
| Tri thức | `team/README.md`, `team/PROJECT_KNOWLEDGE.md`, `experiments/registry.csv` | Bổ sung kết quả mới và interruption; không thay lịch sử bằng SHA mới |
| Portable hashes | `.gitattributes` | Chỉ pin EOL cho source/tests B05 mới và giữ nguyên bytes receipt B05, tránh Git đổi hash qua Windows/Linux |

Kiểm tra âm end-to-end trên **bản sao** local: thiếu ba ca → exit2; sửa actual
weather input hash → exit2; sửa effective bootstrap của baseline trong receipt
→ exit2 vì published receipt hash khác. Không tạo output score ở các ca này.
Original raw receipts và notebook/JSON checkpoint không bị sửa.

Kiểm chứng sau lưu source commit local `28ae9f6`: clone sạch **không overlay**,
không generated/corpus, **53 tests passed** trong 1.64s; hash source B05 và
receipt lịch sử khớp từng byte nhờ attributes chỉ áp cho files B.
Strict suite assembly chạy lại sau commit exit0, toàn bộ comparison giữ nguyên.
Python đã cài được dùng lại; clean dependency install vẫn NOT RUN.
