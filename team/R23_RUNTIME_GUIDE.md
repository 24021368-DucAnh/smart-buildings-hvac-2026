# R23Fast M45 — runtime và cách nộp

M43 đã timeout ở hidden evaluation. Prototype M44 đã bị loại do action/RNG drift, không nộp; xem R23_RUNTIME_M44_FAILED_PARITY_20261212.json. M45 sửa cách tái tạo first-stage plan. Không nộp lại nguyên M43. R04 vẫn là
baseline; best score đã xác nhận của R20 là 0.00949. M45 là bản runtime mới,
chưa có điểm Kaggle và chưa chứng minh đạt 0.00938. Full DEV-SMALL hiện đã audit đủ 10 arm: controller CPU nhanh 2,14x và trùng hành vi R23 gốc; mean loss giảm 0,0864% so với R04, nhưng Atlanta/Phoenix tăng total loss và Phoenix vượt comfort gate gốc. M45 là bản nộp thăm dò, không promote thay R04 hoặc tự thay bản R20 tốt nhất.

## Hai notebook có mục đích khác nhau

| File | Mục đích | Internet |
|---|---|---|
| `Team3_R23Fast_M45_20261212.ipynb` | Notebook competition, tự chứa controller và adapter chính thức | OFF |
| `kaggle-r23fast-cpu.ipynb` | Đối chứng R04/R23Fast trên năm ca DEV, kèm original R23 shadow | ON để setup |

Không nộp notebook nghiên cứu CPU vào competition. Source và dấu trạng thái
được khóa trong manifest đi cùng từng gói. Đọc kết quả đo trong
`team/report/R23_RUNTIME_RESULTS_20261212.json` và báo cáo cùng tên `.md`.
Nếu chúng còn ghi RUNNING/PARTIAL thì không diễn giải thành full pass.

## Người dùng nộp M45

1. Kaggle → Code → New Notebook → File → Import Notebook. Chọn đúng file M45.
2. Gắn dữ liệu cuộc thi `neurips-2026-smart-buildings`; chọn CPU/None và
   Internet OFF. Code dùng NumPy/SciPy/Numba sẵn trong môi trường.
3. Save Version → Save & Run All. Chờ phiên bản đã lưu chạy thành công.
   Numba biên dịch trước khi inference server nhận request; không dựa vào
   disk cache hoặc GPU. Nếu Numba không import/compile được, gửi log để sửa;
   không âm thầm quay về M43 chậm.
4. Kiểm tra quota hiện trên giao diện, rồi Submit phiên bản M45 thành công.
   Gửi version URL, trạng thái và điểm. Public gateway thành công chưa chứng
   minh hidden evaluation sẽ đủ thời gian. Không có automatic submit trong gói.

## Chạy nghiên cứu trên Kaggle CPU khi cần kiểm lại

Giải nén `kaggle-r23fast-cpu-delivery.zip`. Tạo Kaggle Dataset **Private** chứa
đúng `r23fast-source.zip.bin`; attach dataset đó vào notebook nghiên cứu.
Import `kaggle-r23fast-cpu.ipynb`, CPU/None, Internet ON, `MODE = "full"`.
Run All. Setup dùng `uv venv`, không yêu cầu apt hoặc ensurepip.

Full là 10 arm: 5 ca × R04/R23Fast, 8640 bước/arm, một worker/thread,
không retry, timeout 3600s/arm và ngân sách 14400s. Trong arm R23Fast,
original R23 cũng đọc cùng observation để kiểm action/RNG và đo CPU riêng.
Chi phí shadow **không có** trong notebook competition. Preflight 288 chỉ
kiểm quy trình, không phải số liệu cải thiện.

Sau khi kết thúc, bấm hai link `r23fast-summary.json` và `r23fast-results.zip`
ở ô run; hoặc mở Output của đúng saved version → thư mục `r23fast-...` →
Download từng file. Giữ ZIP nguyên vẹn và gửi cả JSON/ZIP để audit. Khi lỗi
vẫn tải chúng; không đổi failed thành verified chỉ vì có output.

## Lệnh local (từ checkout có data, Python đã kích hoạt)

```powershell
python -B -m pytest -q -p no:cacheprovider tests/test_r23_runtime.py tests/test_r23_runtime_divergence.py tests/test_r23_runtime_action_reconstruction.py tests/test_r23_runtime_plant.py tests/test_r23_runtime_packaging.py tests/test_expected_regret.py tests/test_nmindui_pressure_trim.py
python -B -m team_tools.run_nmindui_r23_fast --steps 288 --scenario building_train_1/fairbanks_1 --experiment-prefix r23fast-smoke-NEWID --timeout-seconds 600 --max-wall-seconds 1200
```

Đổi NEWID thành tên mới, không ghi đè run. Không chạy trùng với full đang chạy.
Full local dùng `--steps 8640` và bỏ `--scenario`; cần source sạch đã commit.
Đo wall/CPU riêng; controller timing không phải toàn bộ thời gian simulator.

## Điều gì thay đổi và đóng góp

Giữ nguyên horizon 12 bước, CEM 32 mẫu/3 vòng, warm start, RNG, guard, học mô
hình, hàm mục tiêu R23 và controller R04. Gộp các phép tính rollout explicit
ON/OFF vào Numba để tránh tạo nhiều mảng tạm, tính Gaussian moments theo cùng
công thức. Reference/AUTO giữ cả code NumPy/SciPy gốc. Plan bước đầu được tính lại bằng NumPy gốc trước khi áp dụng/lưu cho learner; chỉ future trajectory dùng kernel.

Không dùng fastmath hoặc xấp xỉ curve; `erfc` và thứ tự cộng vẫn có thể khác
bit cuối so với SciPy/NumPy. Vì vậy B đo sai khác cả prediction, action, RNG,
loss, comfort và runtime; không tự suy tương đương tuyệt đối trên hidden.
Kernel là bản chuyên biệt của mô hình R23: nếu sửa `_energy`, `_stage`,
`_predict` hoặc objective ở bản nghiên cứu sau thì phải sửa/đối chứng kernel
tương ứng; không chỉ override hook Python rồi mặc nhiên nghĩ kernel dùng nó.
Đây là đóng góp về khả năng thực thi/kiểm chứng, không là một gain leaderboard
mới. Mã runtime, tests và đóng gói có Codex hỗ trợ; nguồn nmindui/starter kit
Apache-2.0 giữ LICENSE/NOTICE. Không suy giờ công cá nhân từ commits.
