# Chạy shadow R06, giữ nguyên action R04

**Preflight đã về:** Fairbanks 288 user-run, receipt/hash đã kiểm; exact action checks 288, mismatch/error 0. Chỉ 52 lượt xếp hạng và chưa có changed proposal/strict improvement, nên chưa đủ chọn R07. Để chốt notebook hôm nay, nếu unit sau sửa đã pass, ưu tiên một ca Fairbanks 2016 trước khi cân nhắc năm ca:

```powershell
& $py -B -m team_tools.run_r06_shadow --case fairbanks --steps 2016 --timeout-seconds 900 --max-wall-seconds 900 --output artifacts/r06-shadow-fairbanks-2016-01
```

900 giây là budget, không phải ETA. Dùng setup interpreter ở phần dưới trong cửa sổ mới. Lượt này vẫn chỉ là chẩn đoán; không dùng reward ngắn để claim gain. Output mới, không ghi đè preflight. Các dòng preflight NOT RUN phía dưới là trạng thái lịch sử lúc giao ban đầu; unit sau fixture fix chưa được báo.

**Cập nhật 11/12:** user báo 31 passed/1 failed ở large-coil pump fixture. Đã đặt OFF cost riêng của ca đó từ 1500 lên 20000 để test nhánh ON; controller/tool không đổi. Unit sau sửa và preflight NOT RUN. Dùng gói snapshot mới hoặc checkout đã có fix; giữ kết quả/gói cũ để truy vết.

Trạng thái giao ban đầu: **IMPLEMENTED, RUNTIME TESTS NOT RUN**. Không phải R07, notebook leaderboard hay bằng chứng tăng điểm. User chạy runtime; Codex viết công cụ/test, kiểm tĩnh, đóng gói và hỗ trợ phân tích.

## Công cụ làm gì?

R04 gốc tạo action. Probe dùng bản sao trạng thái/inputs để gọi dispatcher và selector R06 đã khóa. Một R04 tham chiếu riêng nhận cùng observation; từng action array phải bằng chính xác, cùng dtype. Lệch thì dừng; lỗi shadow/fallback/thiếu bước khiến receipt không hợp lệ. Probe không chọn action đưa vào simulator.

Ở mỗi decision, công cụ đếm phương án không ràng buộc đổi winner, R06 có chọn row mới hay không và các lý do loại: fan, chiller, coil ở một zone, miss ở một zone, không giảm strict proxy, hoặc giữ OFF. Một đề xuất có thể vi phạm nhiều lý do; xem bảng combination thay vì cộng các lý do như các sự kiện độc lập. Một bảng khác đếm row trên grid, tính lặp qua decisions.

Khi đã có plan R04 của mọi AHU, công cụ giữ các AHU khác nguyên và thay thử đúng một AHU. Lệnh pump được tính từ coil, supply và water cùng bước bằng công thức source. AHU khác có thể chi phối max và che sự tăng cục bộ. Chỉ số pump pressure/threshold không phải điện năng, actual boost execution hoặc future return. Có `water_slot_present` để phân biệt metadata; công cụ không gọi nhánh boost giả định.

## 1. Chạy unit test trước (PowerShell mới)

Mở terminal ở root checkout có công cụ mới. Dùng môi trường dự án đã cài dependency; nếu venv nằm ngoài checkout, đặt biến môi trường `HVAC_PYTHON` tới interpreter đó trước. Không cần cài lại chỉ để chạy công cụ.

```powershell
$py = $env:HVAC_PYTHON
if (-not $py) { $py = Join-Path (Get-Location).Path '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $py)) { throw 'Đặt HVAC_PYTHON tới python.exe của môi trường dự án rồi chạy lại.' }
& $py -B -m pytest -q -p no:cacheprovider tests/test_r06_shadow.py tests/test_run_r06_shadow.py tests/test_r06_shadow_packaging.py
```

Gửi nguyên output nếu fail; chưa chạy simulator khi test fail. Không coi test pass là gain. Lệnh dùng trực tiếp python, không cần bật quyền thực thi `.ps1`.

## 2A. Chạy local, từng mốc riêng

Preflight một ca, 288 bước để kiểm luồng và identity:

```powershell
& $py -B -m team_tools.run_r06_shadow --case fairbanks --steps 288 --output artifacts/r06-shadow-preflight-01
```

Chỉ khi `DIAGNOSTIC_COMPLETE`, chạy chẩn đoán năm ca, bảy ngày mỗi ca:

```powershell
& $py -B -m team_tools.run_r06_shadow --case all --steps 2016 --timeout-seconds 900 --max-wall-seconds 3600 --output artifacts/r06-shadow-diagnosis-01
```

Một worker/thread; không retry. Trần 900 giây mỗi ca, 3.600 giây cho lượt; không có chế độ full 8.640. Nếu timeout, giữ thư mục và gửi summary/log, chưa tự chạy lại. Các bước chuẩn bị/hash/export có thể thêm ít thời gian ngoài thời gian child simulator. Khi chạy lại, dùng hậu tố `-02`, không xóa hoặc ghi đè `-01`.

Xem tiến độ trong `artifacts/r06-shadow-diagnosis-01/shadow-summary.json` và log mỗi ca, ví dụ:

```powershell
Get-Content artifacts/r06-shadow-diagnosis-01/fairbanks/evaluator.log -Tail 20
```

## 2B. Chạy Kaggle CPU thay cho local

Gói delivery gồm `kaggle-r06-shadow-cpu.ipynb`, `r06-shadow-source.zip.bin`, manifest và hướng dẫn này. Dùng gói đã giao; không đổi source archive giữa các lượt.

1. Tạo notebook Kaggle mới → File → Import Notebook → chọn `kaggle-r06-shadow-cpu.ipynb`.
2. Tạo Dataset **Private** chứa đúng file `r06-shadow-source.zip.bin` (giữ tên và phần mở rộng). Add Input dataset vào notebook.
3. Settings: **Accelerator None**, **Internet ON**. Notebook dùng helper uv/Python 3.12 từ bộ R04 đã sửa lỗi ensurepip. Setup cài các dependency đã pin; không dùng `python -m venv` hệ thống.
4. Ô settings mặc định `CASE="fairbanks"`, `STEPS=288`. Run All. Cuối ô đọc `DIAGNOSTIC_COMPLETE` và kiểm exact action checks = 288.
5. Sau preflight thành công, chạy version mới với `CASE="all"`, `STEPS=2016`; giữ budget và sample cap. Không cần chạy lại local nếu đã chọn Kaggle. Mỗi lần notebook sinh output ID mới.
6. Cuối notebook bấm link **shadow-summary.json** và **r06-shadow-results.zip**. Nếu xem version đã lưu: mở Output → thư mục `r06-shadow-...` → tải hai file đó. Không chỉ Download Notebook.

Kaggle setup có budget subprocess riêng 900 giây ngoài budget mô phỏng; thời gian và snapshot SHA thực được ghi trong `kaggle-setup.json`. Nếu setup lỗi, ZIP vẫn có file này; gửi lại cả lỗi. `Succeeded` của notebook không thay thế `DIAGNOSTIC_COMPLETE` trong summary.

## 3. Gửi kết quả nào?

- Local: `artifacts/r06-shadow-diagnosis-01/shadow-summary.json` và `r06-shadow-results.zip` cùng thư mục.
- Kaggle: hai file trên trong output `r06-shadow-...`.
- Nếu lỗi: vẫn gửi ZIP/summary đã có và dòng lỗi cuối. Không sửa JSON hoặc gate để chuyển trạng thái.

ZIP chứa summary, source/input pins, receipt từng ca, samples JSONL và evaluator logs; không chứa simulator dataset/plots. Raw kết quả giữ private/local. Agent sẽ kiểm identity, completeness, provenance và reason counters trước khi diễn giải.

`case-receipt.json` do tiến trình cha ghi kể cả khi child chưa tạo được `shadow-case.json` hoặc đã timeout. Timeout có thể mất counters đang ở RAM; không suy chúng bằng 0 từ receipt thiếu dữ liệu. `STARTED` trong lúc chạy không phải completed.

## 4. Đọc kết quả và chọn bước phát triển

- `exact_action_checks` phải bằng steps ở từng ca, mismatch = 0, complete steps = steps và không có diagnostic error/fallback.
- `unrestricted_rejection_reasons_overlapping`: nguyên nhân loại các winner không ràng buộc; `...combinations` cho biết overlap.
- `strict_improving_grid_row_reasons_overlapping`: các ràng buộc chặn row có proxy tốt hơn; đây là row count, khác decision count.
- `unrestricted_global_pump_increase` / `r06_selected_global_pump_increase`: chỉ các winner khác reference, tính theo cùng trạng thái và các AHU khác giữ R04.
- Samples lưu **N decision có đổi winner đầu tiên** (mặc định 200/ca), có reference/unrestricted/R06-selected và top 3 theo post-cost. Cap không dừng counters. Đây không phải mẫu ngẫu nhiên/đại diện; không suy tần suất toàn bộ từ riêng JSONL.
- OFF reference có cost/miss riêng; các grid row lưu cả native/post cost và thứ hạng stable để đọc được vì sao OFF được giữ.

Giới hạn nhỏ đã ghi nhận qua review: sau một fallback native, thông báo fallback có thể lặp ở bước sau vì counter native là tích lũy. Receipt đã bị đánh dấu không hợp lệ từ fallback đầu; không dùng số error này như số sự kiện fallback độc lập. Runtime/overhead của probe chưa được đo; budgets là trần, không phải ETA.

Ngay cả khi counters giống R06 full, đây là shadow trên trajectory R04. 288 bước chỉ kiểm luồng; 2.016 bước chỉ chẩn đoán. Không dùng loss/return trong evaluator log để tuyên bố candidate tốt hơn, không thay protocol/gates cũ và không mở holdout.

Giả thuyết tiếp theo chỉ chọn sau dữ liệu: dominance quá chặt, proxy bỏ sót composition, hay phần khác. Nếu cần candidate mới, đóng gói đối chứng đầy đủ với R04 riêng. Controller hash hiện giữ nguyên; không phát hành notebook leaderboard cho mốc tooling này.

## Rebuild (chỉ đóng gói, không chạy thí nghiệm)

```powershell
& $py -B -m team_tools.build_r06_shadow_package --output artifacts/r06-shadow-package-02
```

Chỉ build sau khi commit và numerical source sạch. Archive khóa theo commit; package manifest ghi source ZIP hash và inherited policy hashes. LICENSE/NOTICE và attribution của starter kit/nmindui được giữ; person-hours chưa có thì unknown.
