# Chạy cặp R01/R04 trên Kaggle CPU

**Trạng thái gói: NOT RUN trên Kaggle.** Đây là notebook nghiên cứu DEV-SMALL. R01 và R04 chạy với cùng driver và cùng 5 kịch bản, mỗi lượt 8.640 bước. Driver dùng 1 worker, 1 thread, không tự thử lại. Trần mỗi lượt là 1.800 giây. Trần cho cả benchmark là 14.400 giây, khoảng 4 giờ, cộng thời gian cài môi trường và đóng gói kết quả.

## Chuyển từ bản 01 sang bản 02

Nếu bản 01 dừng ở bước tạo môi trường vì thiếu ensurepip, nhập lại **kaggle-r04-cpu.ipynb** từ thư mục **kaggle-r04-cpu-20261210-02**. Gắn lại Dataset Private đã có. File nguồn giữ cùng SHA-256 nên chỉ cần thay notebook. Mở phiên Kaggle mới và để **EXPERIMENT_PREFIX = None** để dùng tên lượt mới.

## Tải lên và chạy

1. Giải nén **kaggle-r04-cpu-delivery.zip** trên máy. Trong Kaggle, tạo một **Dataset Private**, tải lên đúng file **r04-source.zip.bin** rồi hoàn tất tạo dataset. Giữ nguyên đuôi **.zip.bin** để notebook có thể tìm và kiểm tra đúng file. Kaggle giải nén các tệp tải lên với đuôi .zip. [Tài liệu Kaggle Datasets](https://www.kaggle.com/docs/datasets).
2. Tạo notebook Kaggle và nhập **kaggle-r04-cpu.ipynb** bằng **File → Import Notebook**. Dùng **Add Input** để gắn Dataset vừa tạo. Giữ notebook ở chế độ **Private**.
3. Chọn **Accelerator → None** và bật **Internet** để cài phiên bản dependency trong pyproject.toml. Notebook cần Python 3.12.x cho driver. Với kernel 3.13 trở lên, notebook dùng python3.12 nếu có, hoặc dùng uv của Kaggle để tải Python 3.12 vào **/kaggle/working/r04-python**. Notebook dùng **uv venv --seed** để tạo môi trường riêng và cài pip. Phiên bản NumPy 2.0.2 và Numba 0.60.0 được kiểm tra trong chính môi trường chạy driver. [Tài liệu uv về tạo môi trường cho notebook](https://docs.astral.sh/uv/guides/integration/jupyter/).
4. Giữ **MODE = "full"** và **EXPERIMENT_PREFIX = None**. Nhấn **Save Version → Save & Run All** để lưu kết quả ở tab **Output**. Nếu chỉ muốn kiểm tra luồng bằng 288 bước trên 3 cặp đầu, chọn **MODE = "preflight"** trước khi chạy. Chế độ preflight luôn để trống mean. Mỗi lần chạy đặt tên mới hoặc để notebook tự sinh tên. [Tài liệu Kaggle Notebooks](https://www.kaggle.com/docs/notebooks).

## Lấy kết quả

Mở **Output** của phiên bản vừa chạy, vào thư mục **r04-…** và tải hai file:

- **r04-summary.json** ghi trạng thái, từng cặp đã xác minh, cổng xét R04, runtime và SHA nguồn. **VERIFIED_FULL** nghĩa là có đúng 10 lượt hợp lệ. Khi đó notebook hiển thị bảng và biểu đồ Δ loss. Số âm có nghĩa là R04 có loss thấp hơn R01 trên kịch bản đó.
- **r04-results.zip** chứa summary, manifest nguồn, log stdout/stderr của driver và toàn bộ receipts, diagnostics, log và output thô dưới **raw/**. Tải cả ZIP nếu cần nhóm kiểm tra provenance, timeout hay lỗi runtime.

Ô chạy cũng hiển thị liên kết tải hai file và cố gắng ghi chúng trước khi báo lỗi. Nếu driver dừng giữa chừng, field **mean_loss** giữ giá trị null. Nếu Kaggle chấm dứt toàn bộ phiên đột ngột, Python không còn cơ hội đóng gói. Khi đó xem log của phiên và tải các file đã được Kaggle giữ lại. Nếu phiên tương tác vẫn chạy, có thể mở các file từ liên kết trong notebook.

Cổng **ELIGIBLE_FOR_REVIEW** chỉ mở bước review kỹ thuật của nhóm. Kết quả này dành cho 5 kịch bản DEV-SMALL. Điểm leaderboard và phê duyệt phát hành thuộc quy trình riêng.

## Nguồn và tái tạo gói

Notebook kiểm SHA-256 của file ZIP rồi tạo một commit Git mới từ nội dung ZIP. Summary ghi cả SHA commit gốc trong manifest và SHA commit mới trong **snapshot_sha**. Gói giữ mã điều khiển từ Git HEAD, bao gồm R01 kế thừa Apache-2.0 và R04 phát triển từ đề xuất pressure trim của thành viên nhóm với điều kiện bảo toàn lưu lượng từng zone. Codex hỗ trợ triển khai, công cụ kiểm tra và đóng gói. [Starter kit chính thức, bản 1fb7560](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5), [nmindui, bản 376604497](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497), [nguồn nhóm](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026).

Nếu nhóm cần tạo lại gói từ checkout sạch, chạy lệnh dưới đây với thư mục đích mới. Builder chỉ đóng gói và kiểm tra file.

```powershell
python -B -m team_tools.build_kaggle_r04_cpu --output artifacts/kaggle-r04-cpu-new-01
```

