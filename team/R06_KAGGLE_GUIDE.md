# Chạy đối chứng R04/R06 trên Kaggle CPU

R06 EXPERIMENTAL / UNIT TESTS NOT RUN. R04 là baseline. R05 đã audit KEEP_R04.

## Bước 1: user kiểm unit trước
Trong checkout nhánh codex/r06-component-guard dùng Python môi trường dự án:

```powershell
& $py -B -m pytest -q -p no:cacheprovider tests/test_r06_component_guard.py tests/test_r06_packaging.py tests/test_r05_post_trim_ranking.py tests/test_r04_milestone_notebook.py
```

Gửi output và commit. Nếu fail, gửi traceback và chưa chạy full Kaggle.

## Bước 2: chạy nghiên cứu
Giải nén kaggle-r06-cpu-delivery.zip. Tạo Dataset Private chỉ chứa r06-source.zip.bin. Import kaggle-r06-cpu.ipynb, gắn Dataset đó và dữ liệu cuộc thi như đợt R05. CPU/None, Internet ON cho setup. Kiểm MODE=full; chạy Save & Run All. Không thay cells hoặc source. 10 arms x8640, budget14400s,1worker/thread,0retry. Khoảng2–3 giờ trước chỉ là tham khảo từ R04/R05, không là SLA.

Tải cả r06-summary.json và r06-results.zip từ Output bản đã chạy; notebook.ipynb không thay thế hai file. Giữ manifest.json, ZIP source và notebook gốc để audit provenance. Trước full có thể đặt MODE=preflight nếu muốn kiểm workflow; preflight không chứng minh gain và có thể chưa có rank change.

## Quyết định
Gain mean>=0.1%, từng ca total regression<=1e-7, comfort<=1e-6, activation/rank activation, provenance và component guard đều phải đạt. Thiếu evidence => INCONCLUSIVE. Không đạt => KEEP_R04. Không dùng kết quả các ca đã xem làm bằng chứng holdout hoặc leaderboard.

Notebook submission R06_M14 là file riêng, Internet OFF, manual Submit; R06 chưa có evidence tăng điểm. Giữ R04 cho lựa chọn đã có evidence. Không tự submit và không vượt quota hiển thị trên tài khoản.
