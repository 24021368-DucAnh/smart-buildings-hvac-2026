# B02 — tiếp nhận bàn giao và hoàn tất A Stage1, 26/11/2026

Nền: main `6fb101e`, A Stage1 `e2c9ae5`; nhánh làm việc bắt đầu tại
`55343d4`. Giữ nguyên notebook/checkpoint và raw receipts đã khóa.

1. Xác minh hai full receipt Stage1 cũ: hash summary, bootstrap thực nạp A,
   numeric sources/config, loader bytes và Python/packages/thread limits.
2. Chỉ chạy ba ca còn thiếu của DEV-SMALL (Denver/Atlanta/Singapore), 8640 bước,
   một worker, thread=1, ngân sách driver 2400s, timeout mỗi ca tối đa 850s.
   Không chạy lại ca đã hợp lệ; không mở generated/holdout, B05/B06 OFF.
3. Ghép đủ đúng năm ca bằng bằng chứng nội dung numerical source tương đương,
   giữ nguyên producer HEAD riêng. So với đủ năm ca A cũ và PID-water đã có.
   Primary: mean(abs(total_reward/8640)); secondary: paired delta, worst case,
   comfort regret, energy và carbon normalized. Không gộp metric khác đơn vị.
   Chỉ gọi cải thiện trên DEV-SMALL nếu mean giảm; mọi ca regression phải báo.
   Không suy rộng điểm/rank Kaggle, không tự chốt G1 hoặc Base cuối.
4. Rà soát có chọn lọc B05 readiness tại commit local `a530376` của clone khác;
   chạy lại offline/tests và kiểm tra các kết luận weather/lag có receipt.
   Tiếp nhận công cụ đúng scope, giới hạn kết luận; không bật controller.
5. Ghi trạng thái C bằng notebook version/submission ID thực. Nếu thiếu giữ
   UNVERIFIED, không gán điểm TransferPolicy 0.41179 cho Safe.
6. Tests phù hợp, fresh-source check, technical review độc lập, diff review;
   cập nhật tri thức/registry có nguồn, AI và thời gian thực đo.

Ruling: producer HEAD có thể khác ở tài liệu/B tools. Chỉ ghép khi core file
hashes, canonical assets, effective A ref/loader/bootstrap và runtime khớp;
không đổi SHA của receipt cũ để vượt kiểm tra.

Nguồn: official starter-kit `1fb7560`, Apache-2.0; policy A của nhóm từ
Git `e2c9ae5` (không suy đoán mức AI của A). Code audit mới AI-assisted Codex.
Wall time/CPU ghi riêng; person-hours chưa có worklog. Không nộp Kaggle trong phiên.

## Tái hiện trên Windows PowerShell

Môi trường/corpus dùng cấu hình nhóm đã cài; không cần corpus để chạy unit tests
hoặc đánh giá official DEV-SMALL. Checkout phải có commit A `e2c9ae5` trong Git
object database (`git fetch origin feature/a-zone`). Không dùng
`team.evaluate_a` mặc định để nhận là Stage1: đường đó vẫn chạy A cũ.

Chạy một ca mới, chọn run ID chưa tồn tại; không sửa HEAD/loader/core trong lúc
job hoạt động. Wrapper dưới đây chính là bootstrap được verifier kiểm tra từ
packaging commit đã khóa, tái dùng toàn bộ batch runner/evaluator hiện có.

```powershell
$env:PYTHONUTF8 = '1'
@'
from team_tools import run_batch as rb
from team_tools.stage1_benchmark import expected_bootstrap
rb.EVALUATOR_BOOTSTRAP = expected_bootstrap()
args = rb.build_parser().parse_args([
    '--suite', 'dev_small', '--scenario', 'building_train_2/denver_8',
    '--policy', 'member_a', '--steps', '8640',
    '--experiment-id', 'stage1-denver-reproduce-UNIQUE01',
    '--timeout-seconds', '850'])
raise SystemExit(rb.run_batch(args))
'@ | .\.venv\Scripts\python.exe -
```

Một lượt độc lập cần 5 ca; CLI assembler yêu cầu hai ca lịch sử đúng receipt đã
khóa cùng ba ca bổ sung. Tạo JSON index local `{ "run_dirs": [ ... ] }` chứa
đúng 5 thư mục Stage1, và index baseline chứa 10 thư mục A cũ/PID-water đã công
bố (có thể dùng index 15 ca cũ; PID được bỏ qua có chủ đích). Raw logs/receipts
không được public Git nên người tái hiện cần tự chạy lại và giữ bằng chứng riêng;
verifier của đợt này không giả receipt mới là những run lịch sử đã khóa.

```powershell
.\.venv\Scripts\python.exe -m team_tools.stage1_benchmark `
  --stage1-index artifacts/stage1-complete-index-20261126.json `
  --baseline-index artifacts/devsmall_complete_index_20261126.json `
  --output artifacts/stage1-assembled-REPRODUCE01.json
.\.venv\Scripts\python.exe -m pytest -q tests/test_stage1_benchmark.py tests/test_prestart_readiness.py
```

Assembler fail hard nếu thiếu/extra/duplicate, chưa đủ 8640, nonfinite, hash sai,
input weather/config khác, runtime khác hoặc effective A ref/loader khác.
Kết quả mới không ghi đè checkpoint/notebook/receipt cũ. Bộ verifier này chủ đích
audit đợt 26/11, không là API nới lỏng để ghép bất kỳ producer nào.

## Ledger gọn của đợt này

- Task 1 VERIFIED: hai receipt cũ khớp core/config/runtime và loader bytes.
- Task 2 INTERRUPTED: Denver run `s1-20261126-184445-...` mất process theo
  turn bị ngắt, không có summary; giữ nguyên receipt và sidecar interruption.
  Ba ca được khởi chạy lại bằng IDs `s1-20261126-185036-...`, không chạy trùng.
- Task 3 VERIFIED offline: weather/lag tái hiện đúng số liệu; readiness khớp
  toàn bộ scenario counts/input hashes. Không thay model/corpus B04.
- Technical review độc lập phát hiện ba thiếu sót ở assembler mới. Đã siết
  exact input set gồm weather, immutable receipt/summary bindings, loader pin;
  kiểm cả platform/PYTHONHASHSEED. Unit tests RED trước implementation và GREEN:
  38 test kết hợp stage1/assembler. Sai dấu productivity và thiếu chia tổng
  weights đã được phát hiện/sửa trong TDD trước khi tính score.
- Fresh source archive không generated: 53 tests đạt; dùng lại Python hiện có,
  không chứng minh clean dependency install. Lần chuẩn bị đầu FAILED do mặc
  định git archive là tar; lần 02 chỉ rõ zip đã đạt, giữ log thất bại.
- Ruling: dùng ledger ngay trong kế hoạch, thay bộ tài liệu/workspace lồng nhau,
  để giữ yêu cầu bàn giao gọn của user. Các raw scripts/logs ở artifacts local.
- Ruling: các ngưỡng 2%/3-of-5 nhận giữa run chỉ được xem là guardrails bổ sung,
  không đổi lời khai thành ngưỡng đã đăng ký trước run Stage1.
- Final code verification VERIFIED: full suite **234 passed +34 subtests**,
  15 dependency warnings, 104.64s. B04 riêng 19 tests đạt, 2.47s. Fresh clone
  riêng tại HEAD `55343d4` có overlay đúng bốn file code/tests mới, không có
  generated/corpus: **53 passed**, 1.71s. Dùng lại Python đã cài, không phải
  clean dependency install. Không thay production code sau lượt full suite.
- Review fixes VERIFIED: các test âm weather thiếu/sai/extra/alias và identity/
  receipt/summary/binding được bổ sung; baseline pin tới Git blob tại `6fb101e`,
  historical Stage1 tới `55343d4`, loader/stock bootstrap tới `0f6d5eb`.
- Task 2 complete VERIFIED: ba full mới đủ 8640, driver1897.272s dưới2400s,
  evaluator wall1895.702s, CPU0.501285core-hours. Cộng hai full cũ thành exact5.
- Task 4 complete VERIFIED: strict assembly exit0, kết quả/paired/components/
  provenance tại `STAGE1_RESULTS_20261126.md/json`; registry đã cập nhật khi
  writer dừng. Mean0.04495711; Atlanta/Singapore regression so A cũ được giữ rõ.
- Task 5 UNVERIFIED: ảnh mới có Safe V2 và Stage1 V2 Notebook Running; không có
  URL/ID/score/artifact match mới. Đã ghi riêng, không hỏi lại hoặc giả điểm.
- Delivery VERIFIED: code commit local `28ae9f6`; clone sạch không overlay53
  tests pass1.64s, source/receipt imported hashes exact. Post-commit strict
  assembly exit0, số không đổi. Staged privacy/EOL/diff review đạt; public files
  không có raw datasets/logs/model/machine paths. Chưa push/PR/merge.
