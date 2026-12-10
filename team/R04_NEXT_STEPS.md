# R04 đã chốt; bước tiếp theo là R05 riêng

User đã chạyunitchecks43passed/1skipped/2subtests và offlineauditVERIFIED,
đủ10arm,0errors,tấtcảgateđạt. Không cần lặp lại những lần chạy đó chỉ vì tài
liệu lịch sử dưới đây còn nhãnNOTRUN. M04 giữ nguyên R04 làm baseline ổn định.

A: review nguồn R04 đã xong; phát triển candidateR05 rankfan sau trim.
B: auditR04 đã xong; chuẩn bị đối chứng mới R04/R05, không sửa runnerR04 cũ.
C: đóng báo cáo R04 bằng số đã audit; chuẩn bị notebook R05 experimental riêng.
R05 chưa chạy và chưa cógain; mọi tests/benchmark mới do user chạy.

---

# Việc tiếp theo — không cần chạy lại đối chứng Kaggle

## File nộp theo mốc

- [M01 — R04 candidate](submission/Team3_R04_M01_20261210.ipynb).
- [M02 — hoàn thiện bằng chứng/provenance A/B/C](submission/Team3_R04_M02_20261210.ipynb).
- [Nhật ký và hash](submission/MILESTONE_LOG.md).

Hai mốc có **cùng code thực thi/control hash**, nên M02 không phải cải tiến
prediction mới. Chọn bản muốn nộp, gắn dữ liệu competition chính thức, CPU,
InternetOFF, Save & Run All, rồi Submit thủ công nếu bản lưu thành công. Không
cần sourceDataset .zip.bin hoặc môi trường uv của notebook nghiên cứu. Đây là
notebook inference, không phải notebook chạy đối chứng. Trạng thái runtime
**PREPARED_NOT_KAGGLE_VERIFIED**; không tự nhận điểm leaderboard.

## Kiểm tra nhỏ do user chạy

Từ rootrepo, trong môi trường Python3.12 của dự án:

```powershell
python -m pytest -q -p no:cacheprovider tests/test_nmindui_pressure_trim.py tests/test_r04_flow_system_invariants.py tests/test_audit_r04_results.py tests/test_r04_milestone_notebook.py
```

Test mới **NOT RUN** trong phiên chuẩn bị. Lệnh này là unit/contract checks với
fixture, không chạy evaluator benchmark hoặc huấn luyện. Trên máy user đã có
script local `CHECK_R04_ABC.ps1` cạnh workspace để dùng đúng environment sẵn có;
script chưa được tự thực thi. Gửi log nếu có lỗi, giữ nguyên output.

## B tải kết quả cũ và audit

Tải `r04-summary.json` và `r04-results.zip` của run `r04-3a8eeaa4eb06` đã hoàn tất.
Không cần chạy lại notebook nghiên cứu3giờ. Khi có file, chạy theo
[hướng dẫn audit](R04_RESULTS_AUDIT_GUIDE.md) với payload nguồn của notebookv2.
Công cụ chỉ đọc/đối soát offline và tái dùng scorer, không gọi simulator.

Nếu tests đạt rồi mới chạy audit, chỉ dùng thư mục output mới. Gửi `audit.json`
và `cases.csv` cho nhóm/Codex. File raw chưa được cung cấp nên audit thực
**NOT RUN**. Chưa merge công cụ mới vào main trước kiểm thử user.

## A/C hoàn thiện báo cáo

A đọc [chứng minh flow, cap, reheat](research/nmindui_20261209/A_FLOW_VERIFICATION.md)
và xác nhận kết quả test. C dùng [báo cáo sơ bộ](research/nmindui_20261209/R04_RESULTS.md),
bổ sung số comfort/cost/carbon đầy đủ sau audit; không lấy các số8chữ số đã làm
tròn để nhận precision cao hơn. Bằng chứng hiện tại là5ca DEV-SMALL giảm mean
loss≈0.121%, không phải Kaggle leaderboard hay mô hình ML mới. Human release
review và điểm leaderboard vẫn cần dữ liệu riêng.

Mọi lần chạy mới (Kaggle/local/Ollama) do user chủ động thực hiện. Codex tiếp tục
phân tích và chuẩn bị bản sửa/file theo mốc, không tự chạy benchmark/submit.
