# Kiểm chứng offline kết quả Kaggle R04/R05

**Trạng thái lúc bàn giao:** công cụ và fixture mới **NOT RUN**. Chờ file
`r05-summary.json` và `r05-results.zip` từ lần chạy Kaggle của người dùng.

## Đầu vào và lệnh chạy

Tải nguyên hai file kết quả từ notebook. Giữ ba file của gói gốc ở local gồm
`manifest.json`, `kaggle-r05-cpu.ipynb` và `r05-source.zip.bin`. Dùng manifest
đáng tin cậy từ gói đã dùng để chạy. Giữ manifest cạnh notebook gốc để kiểm SHA-256
trên byte của notebook và đọc metadata cùng literals trong ô `helpers`.

Gói `kaggle-r05-cpu-20261210-01` dùng source commit
`e38b916721a05c2c69804b0f41968fd194171ce5` và source ZIP SHA-256
`2a98842da4610d740899e82c3bb2df8baa7761a328fc94baaa892bb26785be7e`.
Mỗi run tự tạo một Kaggle Git snapshot từ payload đó. Audit đối chiếu snapshot
qua summary, driver, assembler và receipt. [Hướng dẫn notebook](R05_KAGGLE_GUIDE.md)

Từ root repo, dùng môi trường dự án Python 3.12 đã có PyYAML. Nếu môi trường
chưa kích hoạt, đặt `$py` thành đường dẫn `python.exe` của môi trường đó. Đặt
file tải về trong thư mục ví dụ bên dưới và chọn output mới mỗi lần audit.

```powershell
$py = 'python'
$runDownloads = "$env:USERPROFILE/Downloads/r05-kaggle"
$package = "artifacts/kaggle-r05-cpu-20261210-01"
$auditOutput = "artifacts/r05-kaggle-audit-01"
& $py -m team_tools.audit_r05_results --results-zip "$runDownloads/r05-results.zip" --summary "$runDownloads/r05-summary.json" --source-zip "$package/r05-source.zip.bin" --package-manifest "$package/manifest.json" --output "$auditOutput"
```

## Đọc kết quả

| Kết quả | Ý nghĩa |
| --- | --- |
| Exit 0, `VERIFIED` | Đủ 5 ca DEV-SMALL × 2 policy × 8.640 bước, nguồn và kết quả khớp |
| Exit 1, `INCONCLUSIVE` | Thiếu hoặc sai bằng chứng, `mean: null`, CSV chỉ có header |
| Exit 1, `INCONCLUSIVE` và `KEEP_R04` | Có bước guard được xác nhận bằng hash từ producer, `mean: null` |
| Exit 2 | Sai tham số hoặc thư mục output đã tồn tại hay không tạo được |

`audit.json` dùng schema `r05-results-audit-v1`, ghi quyết định, các gate, lỗi,
hash, và số theo ca. `cases.csv` ghi R04 làm `baseline`, R05 làm `candidate`
và delta R05 − R04. Mean chỉ xuất hiện sau khi assembler và scorer hiện có xác
nhận đủ bộ so sánh. Bộ đầy đủ vẫn có thể trả `KEEP_R04`, ví dụ khi audit xác
nhận không có lần thay đổi xếp hạng. `ELIGIBLE_FOR_REVIEW` chuyển kết quả DEV-SMALL
sang bước review kỹ thuật. Điểm leaderboard và phê duyệt phát hành cần bằng
chứng riêng.

Audit xác minh byte của ZIP nguồn, byte hai bản summary, source manifest của
export, hash theo arm và runtime. Tool kiểm counter và giới hạn quạt/lưu lượng
cho cả R04 lẫn R05, cùng counter xếp hạng của R05. Nó so sánh đường dẫn Kaggle
tuyệt đối như chuỗi, giữ nguyên receipt khi đưa vào assembler, và chỉ đọc các
file local đã chọn hoặc đã stage. Snapshot Git object không nằm trong export.
Audit đối chiếu tính nhất quán của bằng chứng đã tải với gói nguồn gốc đã biết.
Phiên audit diễn ra offline và chỉ dùng dữ liệu đã xuất từ notebook nghiên cứu.

## Kiểm thử chạy thủ công

```powershell
& $py -m unittest discover -s tests -p "test_audit_r05_results.py" -v
& $py -m unittest discover -s tests -p "test_audit_r04_results.py" -v
```

Hai lệnh kiểm những ca tổng hợp trong thư mục tạm, bao gồm full, thiếu arm,
guard, thay đổi manifest/counter, audit sang report và tương thích R04. Trạng thái **NOT RUN** lúc
bàn giao. Công cụ, fixture và hướng dẫn do Codex hỗ trợ. Audit tái sử dụng
harness của nhóm kế thừa starter kit Apache-2.0 và thử nghiệm policy nmindui.
Giờ công người chưa được cung cấp. [Starter kit](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5), [Policy nmindui](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497)
