# C — Đọc full R07 và chốt notebook trong hôm nay

Mốc này chỉ thêm công cụ offline/tài liệu. Controller, runner, auditor và notebook đã pin không đổi. Unit mới **NOT RUN**; user chạy các lệnh dưới đây trong checkout branch `codex/r06-component-guard`. Không cần dừng hoặc chạy lại Kaggle R07.

## 1. Môi trường và unit của công cụ mới

Ở root checkout đúng branch, dùng Python dự án hiện có. Đặt `HVAC_PYTHON` tới interpreter đó nếu `.venv` không nằm trong checkout này. Không tạo/cài môi trường mới chỉ để chạy test.

```powershell
$py = $env:HVAC_PYTHON
if (-not $py) { $py = Join-Path (Get-Location).Path '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $py)) { throw 'Đặt HVAC_PYTHON tới Python dự án hiện có.' }
& $py -B -m pytest -q -p no:cacheprovider tests/test_report_r07_results.py tests/test_analyse_r07_windows.py tests/test_report_r05_results.py tests/test_report_r06_results.py
```

Gửi output thật; nếu fail thì giữ receipt, sửa công cụ trước khi tin báo cáo. Static syntax/hash check không thay thế unit này. Các fixture trong tests là dữ liệu tổng hợp, không phải kết quả full R07.

## 2. Tải kết quả đúng từ Kaggle

Khi notebook CPU hoàn tất, xem dòng cuối và tải **cả** `r07-summary.json` và `r07-results.zip` từ links cuối hoặc tab Output trong thư mục `r07-...`. Giữ nguyên file, không mở rồi save lại JSON. Tải notebook `.ipynb` không thay hai file này. Nếu có tên `(1)`, dùng đúng tên đó khi đặt biến dưới đây.

```powershell
$summary = Join-Path $env:USERPROFILE 'Downloads\r07-summary.json'
$results = Join-Path $env:USERPROFILE 'Downloads\r07-results.zip'
$package = Join-Path (Get-Location).Path 'artifacts\kaggle-r07-cpu-20261211-01'
```

`$package` phải là thư mục gói CPU gốc đã giao, chứa `manifest.json` và `r07-source.zip.bin`; nếu ở nơi khác sửa biến, không build package mới. Source ZIP SHA256 gốc:

```text
af88992b34b150d72395538a587201c692118b1aef6c303dc6a8c201ea2e3219
```

## 3. Audit trước, rồi mới xuất report/windows

Mỗi output phải là thư mục mới; nếu đã có `-01`, dùng `-02` và giữ toàn bộ lượt cũ. Không ghi đè evidence lỗi.

```powershell
& $py -B -m team_tools.audit_r07_results --summary $summary --results-zip $results --source-zip (Join-Path $package 'r07-source.zip.bin') --package-manifest (Join-Path $package 'manifest.json') --output artifacts/r07-kaggle-audit-01
```

Chỉ khi audit `VERIFIED`, dùng chính `audit.json` vừa xuất:

```powershell
& $py -B -m team_tools.report_r07_results --audit artifacts/r07-kaggle-audit-01/audit.json --output artifacts/r07-report-01
& $py -B -m team_tools.analyse_r07_windows --audit artifacts/r07-kaggle-audit-01/audit.json --results-zip $results --output artifacts/r07-windows-01
```

Reporter tạo JSON/Markdown, CSV water diagnostics, hai PNG và manifest hash. Windows tool kiểm SHA của raw ZIP, summary và reward CSV theo audit; yêu cầu timestamp cách 300 giây, hai arm khớp timestamp/occupancy và weights. Nó đối chiếu lại tổng reward/components/meters với audit, rồi tách occupied/unoccupied. Delta contributions dùng mẫu số đủ 8640 bước nên cộng lại được; window mean ghi riêng, null nếu không có hàng. Đây là phân rã mô tả, không xác định causal effect của reset event.

Nếu tool từ chối, gửi lỗi và đường dẫn evidence. Không đổi threshold, không xóa row hoặc bù số liệu. Pump electricity không có meter riêng trong CSV; chỉ báo measured electricity cost của cả building. Chưa có full R07 thật nên các output trên chưa được tạo/kiểm bằng kết quả thật ở mốc này.

## 4. Quyết định phát hành

- Đủ 10 arms/5 ca/8640 bước, source/input provenance hợp lệ và audit VERIFIED.
- Giữ gate gốc: relative mean gain ít nhất 0.1%; từng ca delta loss ≤ 1e-7, delta weighted comfort ≤ 1e-6. Activation theo water lowered steps và water-reset contract hợp lệ, không dùng fan trim thay thế.
- `ELIGIBLE_FOR_REVIEW` là đủ điều kiện xem xét, không tự duyệt của người A/C. Đọc các ca và meter tradeoffs trước khi chọn notebook.
- `KEEP_R04`, partial/timeout, chưa đủ provenance hoặc chưa đủ thời gian: giữ R04 làm lựa chọn hiện tại. Không gọi unit/smoke pass là full improvement.
- Nếu chọn R07, user kiểm gateway và nộp đúng notebook competition M17 đã pin theo quota hiển thị. Không nộp notebook CPU nghiên cứu.

Competition file: `Team3_R07_M17_20261211.ipynb`; source snapshot `5188e8f224f65779cc85db88cc08d903c240d4ed`. Control SHA256:

```text
1726284d8b096ca278f1713ce1e5ca0291f58d9d33e6c716ef80afe5f4eb1cea
```

Ghi đúng URL/version, control hash, timestamp và score thật sau khi Kaggle chấm. Điểm 0.00938 chỉ xác nhận từ scored submission; không suy từ DEV hoặc hai con số làm tròn. Bản đã chấm tốt nhất và bản DEV đủ gate cần phân biệt trong ledger.

## 5. Đóng góp C và bàn giao

C phụ trách liên kết plant reset với hành vi toàn hệ thống, kiểm gói CPU/competition tách biệt, release/rollback và source-version binding. Phần đóng góp phải có evidence thực, không tự ký thay người khác. Tool/docs và code có Codex hỗ trợ; human hours unknown nếu chưa có log.

Đề xuất freeze 23:00, trước mốc user yêu cầu 23:59 ngày 11/12/2026 giờ Việt Nam. Không mở full mới sau 17:30; tối đa một candidate nữa nếu dữ liệu R07 chỉ ra cơ chế và còn đủ unit/smoke/full/audit/gateway budget. Xem [lộ trình A/B/C](../ROADMAP_00938_20261211.md).


## Cập nhật sau full 11/12

R07 đã VERIFIED đủ10arms nhưng KEEP_R04: mean loss tăng0.0458462%, Fairbanks/Denver fail loss gate. Xem [phân tích đầy đủ](../research/nmindui_20261209/R07_RESULTS.md). Offline report/windows đã chạy trên export thật và có raw crosscheck độc lập; unit mới vẫn NOT RUN. Không promote R07 hoặc thay controller/notebook đã pin. Các nhãn đang chờ trong tài liệu giữ lại bối cảnh trước kết quả.
