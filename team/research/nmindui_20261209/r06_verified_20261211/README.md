# R04/R06 export đã audit — 11/12/2026

VERIFIED/KEEP_R04, 5 ca × 2 policy × 8.640 bước. Raw ZIP, receipts và input data giữ local. audit.json cùng report/plots là bằng chứng portable; source, source ZIP, input và diagnostic hash đã đối chiếu.

User gửi ZIP và dán JSON. Bytes dán khác archived summary nhưng parsed JSON bằng nhau. Audit 01 INCONCLUSIVE được giữ local; không sửa checker. Audit 02 dùng nguyên byte của member r06-summary.json trong ZIP: kiểm tra equality nội bộ archive, không phải tải summary độc lập hoặc chạy lặp lại. Xem received_provenance.json.

Gain 0; accepted 0/101.855 lượt đánh giá. Cả 1.953 đề xuất không ràng buộc đều bị loại. 438.255 eligible alternatives là tổng row qua điều kiện yếu, tính lặp qua các quyết định; không phải số action mới. Không đặt R06 làm mặc định hoặc suy gain leaderboard.
