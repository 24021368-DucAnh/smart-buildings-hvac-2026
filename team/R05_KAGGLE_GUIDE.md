# Chạy đối chứng R04/R05 trên Kaggle CPU

**Kết quả đã audit: VERIFIED, KEEP_R04.**
[Báo cáo R05](research/nmindui_20261209/r05_verified_20261210/R05_RESULTS.md)
ghi mean loss tăng 0,0054196016% so R04. Hướng dẫn dưới đây dùng khi cần
tái tạo một đối chứng mới; không phải tác vụ còn đang chờ.

Đối chứng DEV-SMALL so R04 với R05. R05 tính fan cost sau trim
cho mỗi phương án trước khi chọn, vì thế lựa chọn nhiệt độ cấp, hồi lưu hoặc
bật/tắt có thể thay đổi. Mức giảm khoảng **0,121%** thuộc đối chứng đã kiểm
R01/R04. [Thiết kế R05](../docs/superpowers/specs/2026-12-10-r05-post-trim-ranking-design.md) ·
[Kết quả đã kiểm của R04](research/nmindui_20261209/R04_VERIFIED_RESULTS.json)

## Notebook nghiên cứu

Từ checkout có source R05 đã commit, chạy kiểm thử trước khi dùng Kaggle.

```powershell
python -m pytest -q tests/test_r05_post_trim_ranking.py tests/test_nmindui_r05_runner.py tests/test_r05_packaging.py
```

Các kiểm thử này kiểm controller với fixture, đường chạy và gói source.
Tạo gói nghiên cứu trong một thư mục mới.

```powershell
python -m team_tools.build_kaggle_r05_cpu --output artifacts/kaggle-r05-cpu-20261210-01
```

1. Import **kaggle-r05-cpu.ipynb** vào Kaggle Code. Chọn CPU (**Accelerator →
   None**) và bật Internet để cài dependency đã khóa cho Python 3.12.
2. Tạo một Dataset **Private** chứa **r05-source.zip.bin** từ cùng gói. Giữ
   đúng tên file và gắn Dataset qua **Add Input**. Notebook kiểm SHA-256
   trước khi mở ZIP.
3. Chạy tất cả ô với **MODE = "full"**. Protocol gồm 5 ca × 2 policy, 8.640
   bước mỗi lượt, 1 worker/thread, tối đa 1.800 giây mỗi lượt và 14.400
   giây mỗi batch, 0 retry tự động. Có thể chọn **preflight** trước để kiểm
   wiring, guard và pins trên 3 ca cố định, mỗi ca 288 bước. Cửa sổ này chỉ
   kéo dài từ Chủ nhật 06:00 đến thứ Hai 06:00. Nếu thấy `rank_changed = 0`,
   kết quả chỉ mô tả cửa sổ đó. Gate về thay đổi lựa chọn áp dụng cho batch
   **full**. Dùng prefix mới cho mỗi lần chạy.
4. Tải **r05-summary.json** và **r05-results.zip** từ ô chạy hoặc mục **Output**.
   Giữ ZIP và log khi setup, driver hoặc cấu trúc bằng chứng báo lỗi.

Notebook hiển thị mean chỉ sau khi xác nhận đủ 10 lượt full. Driver yêu cầu
mean loss giảm ít nhất 0,1%, mức tăng total loss từng ca tối đa $1\times10^{-7}$,
mức tăng weighted comfort loss từng ca tối đa $1\times10^{-6}$, guard bằng
0, pins hợp lệ và ít nhất một lần R05 thực sự thay đổi lựa chọn xếp hạng.
Một batch đủ 10 lượt có thể kết thúc **KEEP_R04**. Nhãn
**ELIGIBLE_FOR_REVIEW** chuyển kết quả sang bước xét duyệt kỹ thuật.

## Notebook nộp thủ công

Bản nghiên cứu đã có: [R05 M12](submission/Team3_R05_M12_20261210.ipynb).
Ưu tiên tái dùng bản này khi source không đổi. Chỉ tạo snapshot vào thư mục
mới khi nhóm cần đóng gói một thay đổi code; M05 dưới đây là ví dụ ID của builder,
không phải notebook cần tìm trong thư mục hiện hành.

```powershell
python -m team_tools.build_r04_milestone --policy r05 --milestone R05_M05_20261210 --output artifacts/r05-milestone-m05-20261210
```

Notebook **Team3_R05_M05_20261210.ipynb** nhúng đủ bốn nguồn controller và
chọn `Team3PostTrimRankingPolicy` qua giao thức chính thức. Gắn dữ liệu cuộc
thi **neurips-2026-smart-buildings**, chọn CPU, tắt Internet và kiểm log của
**Save & Run All**. Sau quyết định của nhóm, người dùng thực hiện
**Submit** và ghi lại submission ID, notebook version, trạng thái và điểm.
