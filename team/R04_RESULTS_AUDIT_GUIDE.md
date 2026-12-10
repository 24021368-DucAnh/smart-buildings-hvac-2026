# Kiểm chứng offline kết quả Kaggle R01/R04

Trạng thái lúc chuẩn bị công cụ: **NOT RUN** trên kết quả Kaggle. Bằng chứng hiện
có từ notebook đã chạy được lưu riêng trong [báo cáo R04](research/nmindui_20261209/R04_RESULTS.md).

## Đầu vào

Tải `r04-summary.json` và `r04-results.zip` của lần chạy đã hoàn tất
`r04-3a8eeaa4eb06`. Tải nguyên ZIP qua file đính kèm của notebook, giữ nguyên
byte của summary, và dùng payload v2 đã gửi cùng notebook nghiên cứu. Danh sách
file tải từ output có trong [hướng dẫn Kaggle](KAGGLE_R04_CPU_GUIDE.md).

- Source commit `6cd9e21959cf7f833c32b432104d6a9dd71c4fb1`.
- SHA-256 của `r04-source.zip.bin` là
  `7b62f01dcc0bd21a638db351bdc7fcdef49c180793bb19537ab485358205242c`.
- SHA-256 của `source-manifest.json` do notebook v2 ghi vào ZIP là
  `81db8396c7884c2caaf3a74ce22aba4a990dd3913d5aac4efe757db1b17572cc`.
- Mỗi run tạo một commit snapshot Kaggle riêng. Audit đối chiếu snapshot đó qua
  summary, driver, assembler và mười receipt. Source payload cố định cung cấp
  byte gốc để đối chiếu các pin. Git commit object của snapshot không có trong
  export.

## Chạy audit

Từ root của repo, dùng Python 3.12 trong môi trường dự án đã có PyYAML. Ví dụ
PowerShell với hai file đã tải vào một thư mục local:

```powershell
$runDownloads = "$env:USERPROFILE/Downloads/r04-3a8eeaa4eb06"
$sourceZip = "artifacts/kaggle-r04-cpu-20261210-02/r04-source.zip.bin"
$auditOutput = "artifacts/r04-3a8eeaa4eb06-audit-01"
.\.venv\Scripts\python.exe -m team_tools.audit_r04_results --results-zip "$runDownloads/r04-results.zip" --summary "$runDownloads/r04-summary.json" --source-zip "$sourceZip" --output "$auditOutput"
```

Chọn một thư mục output mới mỗi lần. CLI đọc ZIP/JSON offline, kiểm cấu trúc ZIP
trước khi copy, rồi chỉ stage các file cần cho assembler vào thư mục tạm.
Đường dẫn tuyệt đối trong receipt được so sánh như chuỗi với danh tính run/arm.
Đường dẫn local được tạo từ cấu trúc ZIP và danh sách arm đã xác minh. Receipt
được lưu nguyên byte khi gọi assembler. Công cụ không gọi evaluator, chạy lại
notebook, cài package hay mở holdout.

## Đọc kết quả

| Output | Nội dung |
| --- | --- |
| `audit.json` | Trạng thái, lỗi nếu có, hash các đầu vào, provenance, gate, mean và số đầy đủ từng ca |
| `cases.csv` | Năm dòng nếu đủ bằng chứng, với R01/R04 và delta R04 − R01 |
| Exit 0 | `VERIFIED` và decision tính lại từ cùng hàm gate của runner |
| Exit 1 | `INCONCLUSIVE`, `mean: null`, CSV chỉ có header, lỗi đầu tiên trong `audit.json` |
| Exit 2 | Tham số sai hoặc thư mục output đã tồn tại/không tạo được |

Audit yêu cầu đúng 5 kịch bản DEV-SMALL × 2 policy × 8.640 bước. Nó kiểm hash
receipt và manifest snapshot từ index, hash summary do run receipt ghi và hash
diagnostics do evaluator summary ghi. Các pin source, assets và weather được
đối chiếu với payload gốc. Các bản ghi bootstrap, runtime/package, thread, retry
và timeout được đối chiếu qua driver và cả mười arm. Thư mục tạm cho phép
`assemble` và `score_results` kiểm exact roster và tính mean chính thức. Công cụ
đối chiếu kết quả với bảng trong report và summary Kaggle.

`weighted_*_loss` là phần weighted của loss mỗi bước. Các cột
`electricity_energy_cost`, `natural_gas_energy_cost`, `total_energy_cost` và
`total_carbon_emitted` là tổng ghi trong meter của simulator, lấy từ
`reward_components.csv`; chúng khác đơn vị loss. Hash CSV đến từ index của
runner. `modeled_fan_Wh_saved` đến từ mô hình trong policy. Exit 0 có thể đi với
`KEEP_R01` khi evidence đủ nhưng gate hiệu năng hoặc activation trượt.
Nếu hash do producer ghi xác nhận có bước chạy guard, audit cũng trả decision
`KEEP_R01` và ghi thông tin arm tại `observed_guard`. Trạng thái vẫn là
`INCONCLUSIVE`, exit 1 và `mean: null` vì bộ so sánh chưa đủ. Guard chỉ có trong
nhãn hoặc thiếu diagnostics khớp hash thì decision là `INCONCLUSIVE`.
`ELIGIBLE_FOR_REVIEW` chuyển kết quả sang review của nhóm. Source-bound
reset/contract review, phê duyệt phát hành và điểm leaderboard vẫn cần bằng
chứng riêng.

Hash offline kiểm tính nhất quán của hồ sơ đã tải và đối chiếu với source v2 đã
biết. Nó không xác thực tài khoản Kaggle hay chứng minh provenance của các file
ngoài những file đã kiểm. Log, chart và timeseries có thể có trong ZIP nhưng audit
không trích xuất chúng. Wall và CPU được báo theo các trường đã ghi; giờ công
con người chưa được cung cấp.

## Test nhỏ

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_audit_r04_results.py -v
```

Fixture dùng số giả chỉ trong thư mục tạm để kiểm full/partial, hash receipt và
diagnostics, pin source, đường dẫn Kaggle, guard đã bind và guard thiếu/sai hash, traversal, symlink và alias ZIP. Test
để người dùng chạy, trạng thái **NOT RUN** lúc bàn giao. Công cụ, fixture và
hướng dẫn do Codex hỗ trợ. Công cụ tái sử dụng scorer của repo và các phần runner
của nhóm dựa trên [starter kit Apache-2.0](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5)
và thí nghiệm dựa trên [policy nmindui](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497).
