# R25 — Phân bổ lượt rời phòng theo tín hiệu nhiệt

Đối chứng R20/M36, nhánh 9447cf5. [Tổng kết nhóm](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/526d51a/team/report/R20_DIAGNOSIS_AND_NEXT_20261212.md)
ghi nhận thiếu log gốc. Đã tìm lại CSV của r20-full-20261211-01 tại máy C.
Ở Fairbanks, tổng −reward lúc 16h đến trước 19h tăng khoảng 0,716 từ R04
sang R20. Số lượt rời được ghi nhận giảm từ 424 xuống 307. Hai số liệu
này gợi ý thử lại cách phân bổ, chưa chứng minh quan hệ nhân quả.

R20 bỏ cả sự kiện nếu số người suy ra từ các phòng không khớp mức giảm
toàn nhà. R25 chỉ xử lý phần bị bỏ. Với s là tín hiệu nhiệt đã trừ trung
vị và chuẩn hóa theo mẫu một người, tìm số nguyên x tối thiểu hóa
Σ(sᵢ−xᵢ)² với Σxᵢ bằng số người rời và 0 ≤ xᵢ ≤ sức chứa còn lại ước tính.
Chi phí giảm 2sᵢ−2k+1 khi thêm người thứ k tại phòng i. Do mức giảm này
giảm dần theo k, lấy các giá trị cao nhất cho nghiệm tối ưu.

Bỏ sự kiện nếu phải dùng mức giảm không dương. Chỉ ghi nhận phần vượt
cả 0 và phương án thay thế tốt nhất hơn 4σ, với σ bằng 1,4826 lần trung
vị độ lệch tuyệt đối so với 0, sàn 0,1 người. Hai tín hiệu dịch ngược chiều
mỗi bên σ làm chênh lệch giảm tối đa 4σ. Bỏ phòng lệch quá nửa người so
với số khớp. Đây là kiểm tra độ nhạy, không phải xác suất phòng trống.
Sức chứa chỉ là ước lượng. Phân bổ nhầm có thể gây thiếu nhiệt kéo dài.
Khác với [đồng thuận theo khoảng](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/43d7a91/team/research/nmindui_20261209/departure_consensus.py),
R25 so chi phí giữa các cách phân bổ nguyên. Không thay đổi điều khiển R20.
Nguồn nmindui V2 và CtrlX theo [R20](R20_RESEARCH.md) và [provenance](PROVENANCE.json).
Codex hỗ trợ thiết kế, lập trình, kiểm thử và phân tích. Chưa ghi giờ công người.

## Tiêu chí trước khi đo

Một cặp Fairbanks DEV-SMALL, 8.640 bước mỗi bên. Một worker, 1.200 giây
tổng, không chạy lại. Yêu cầu khớp nguồn và đầu vào, 0 bước fallback,
có phòng được giải phóng thêm, loss giảm ít nhất 0,1% so R20 và chênh
phạt comfort có trọng số ≤ 1e-6. Nếu trượt, dừng và không nộp M45.
Nếu qua, kiểm tra Denver trước khi cân nhắc nộp thử. Chưa thay R04 hay
khẳng định lợi ích trên toàn bộ 5 ca.

    python -m team_tools.run_nmindui_r20 --assignment --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r25-fairbanks-20261212-01 --max-wall-seconds 1200
