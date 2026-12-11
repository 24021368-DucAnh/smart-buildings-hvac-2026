# R08 — Nhận kết quả, audit và quyết định A/B/C

Controller R08 và gói CPU/M18 đã giao giữ nguyên. Hai công cụ offline mới chưa có kết quả full R08 thật để xử lý; unit mới **NOT RUN**. Không tạo notebook prediction khác cho mốc này. R04 là baseline/fallback, goal0.00938 chưa đạt.

## Unit công cụ offline — user chạy riêng

Đứng ở root checkout đúng branch và dùng interpreter dự án hiện có. Đặt `HVAC_PYTHON` nếu `.venv` ở worktree khác; không cài môi trường mới.

```powershell
$py = $env:HVAC_PYTHON
if (-not $py) { $py = Join-Path (Get-Location).Path '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $py)) { throw 'Đặt HVAC_PYTHON tới Python dự án hiện có.' }
& $py -B -m pytest -q -p no:cacheprovider tests/test_report_r08_results.py tests/test_analyse_r08_windows.py tests/test_report_r07_results.py
```

Test fixtures là synthetic contracts, không kết quả competition. Suite này không thay unit/smoke controller trong [guide R08](../R08_KAGGLE_GUIDE.md). Nếu fail, gửi output; không dùng báo cáo chưa kiểm để promote candidate.

## Khi full Kaggle xong

Tải `r08-summary.json` và `r08-results.zip` từ links cuối hoặc Output/r08-..., giữ nguyên bytes. Download notebook `.ipynb` không thay hai file này. Dùng manifest/source ZIP gốc đã giao, không build gói mới để audit lượt cũ.

```powershell
$summary = Join-Path $env:USERPROFILE 'Downloads\r08-summary.json'
$results = Join-Path $env:USERPROFILE 'Downloads\r08-results.zip'
$package = Join-Path (Get-Location).Path 'artifacts\kaggle-r08-cpu-20261211-01'
& $py -B -m team_tools.audit_r08_results --summary $summary --results-zip $results --source-zip (Join-Path $package 'r08-source.zip.bin') --package-manifest (Join-Path $package 'manifest.json') --output artifacts/r08-kaggle-audit-01
```

Nếu gói ở nơi khác, sửa `$package`. Mỗi output mới; nếu `-01` đã có thì dùng `-02`, giữ failed receipt. Không sửa JSON/checker nếu outer/inner bytes không khớp. Nếu chỉ có pasted JSON, lưu rõ nguồn/định dạng và giới hạn so sánh; không giả hai bản tải độc lập.

**Chỉ khi audit VERIFIED**, chạy:

```powershell
& $py -B -m team_tools.report_r08_results --audit artifacts/r08-kaggle-audit-01/audit.json --output artifacts/r08-report-01
& $py -B -m team_tools.analyse_r08_windows --audit artifacts/r08-kaggle-audit-01/audit.json --results-zip $results --output artifacts/r08-windows-01
```

Reporter kiểm lại đúng schema/candidate/source pins, đủ5pairs8640, original gates và `valid_boost`. Activation phải là `r08_raised_steps`; target increase/max increase được báo, không dùng R07 lowered counters hoặc fan trim. Nó xuất Markdown/JSON, boost CSV, hai PNG và manifest. Đây là kiểm nhất quán audit được cung cấp, không chứng thực một JSON tự tạo.

Window analyzer pin ZIP, summary và CSV hashes theo audit, kiểm timestamp300s/occupancy/weights khớp, rồi đối chiếu tổng reward/components/meters. Occupied/unoccupied contributions đều chia8640 để cộng được; subset mean tách riêng và null khi rỗng. Phân nhóm theo thời gian không chứng minh causal effect của một boost event. Electricity meter vẫn là cả building, không phải pump riêng.

## A/B/C đọc và chốt

| Vai | Đọc gì | Kết luận được phép |
|---|---|---|
| A: zone/comfort | Per-case comfort, occupied windows, current-state invariants và future recovery | Xác định regression/điểm cần giải thích; không suy guarantee từ cùng-state proof |
| B: evaluation/pump | Ten source-bound arms, components, meters và raised activation | Đủ dữ liệu/gates hay chưa; không quy điện tổng thành pump hoặc extrapolate DEV sang leaderboard |
| C: plant/release | Gate decision, đúng package/control hash và gateway/version | Đề xuất candidate cho người dùng nộp; giữ R04 nếu thiếu evidence/regression/thời gian |

Original gates giữ nguyên: gain>=0.1%, mỗi ca delta loss<=1e-7, comfort<=1e-6, activation/provenance và anticipatory_boost_contract hợp lệ. `ELIGIBLE_FOR_REVIEW` không tự ký G1 hoặc nộp Kaggle. Nếu KEEP_R04/partial/timeout thì giữ R04; không chỉnh threshold sau khi xem kết quả.

M18 control SHA256 `bd7457a62b6112c8b1b0bb898fdc2bc8351bae013603b10db6d91ccf012c602a`, source snapshot `cd6a58192063ea37c51413bad3d5133d1ca5859d`. Actual scored submission mới xác nhận điểm; 0.00952→0.00938 là khoảng cách displayed1.47%, không forecast. Freeze đề xuất23:00, deadline user trước23:59 ngày11/12 giờ Việt Nam. Chỉ user kiểm/nộp theo quota hiển thị.

Đóng góp mốc offline: A xác định giới hạn giải thích comfort, B triển khai phép kiểm/nguồn/metrics, C đưa thành quy trình release tái lập. Tools/docs/tests có Codex hỗ trợ; không suy human hours. Xem [phương pháp R08](R08_METHOD_AND_ABLATION.md).
