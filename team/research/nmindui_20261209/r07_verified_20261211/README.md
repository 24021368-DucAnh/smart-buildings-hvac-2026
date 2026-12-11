# R07 full — VERIFIED, KEEP_R04

Run `r07-e776979058bc`, năm cặp R04/R07 × 8640 bước. Source ZIP và manifest gốc đã được raw auditor kiểm. Mean loss R04 0.011317605897921718; R07 0.011322794589075884, tăng 0.04584619045%. Không promote R07.

`audit.json` là portable audit; `R07_RESULTS.*`, hai PNG và water CSV là offline report. `windows/` chứa phân rã theo occupancy, với mẫu số đủ 8640 bước. `raw_crosscheck.json` ghi phép cộng CSV bằng stdlib độc lập với hai reporter. Các export manifests pin bytes của file xuất; raw ZIP, logs/receipts và dữ liệu simulation giữ local.

User cung cấp ZIP và pasted summary. Pasted JSON bằng nội dung summary trong ZIP nhưng không bằng bytes. Auditor dùng summary member nguyên byte từ cùng ZIP: đây không phải hai bản tải độc lập. Xem `received_provenance.json`; không sửa checker hoặc giả replication độc lập.

Offline auditor/reporter/window analysis đã chạy trên kết quả thật, không chạy simulator/test suite mới. Unit mới của reporter/windows vẫn NOT RUN; một lượt export thành công không thay unit coverage. Hai PNG đã được mở kiểm labels/scales/case membership.

Giữ R04 làm baseline; không có score R07 leaderboard hoặc bằng chứng đạt0.00938. Xem [phân tích và quyết định](../R07_RESULTS.md).
