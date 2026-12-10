# Phần đóng góp và bằng chứng để viết báo cáo

## Tình trạng kết quả

**R04 đã cải thiện loss trên bộ DEV-SMALL; R05 chưa có kết luận.** Không có
điểm leaderboard được xác minh trong các bằng chứng hiện có. Unit checks chứng
minh hành vi phần mềm trên fixture, không đo chất lượng điều khiển thực nghiệm.

| Lớp | Kế thừa và thay đổi | Bằng chứng hiện có | Giới hạn kết luận |
| --- | --- | --- | --- |
| Starter kit | Simulator, observation/action, reward và gateway chính thức | Provenance và source pins | Hạ tầng kế thừa, không phải đóng góp thuật toán của nhóm |
| nmindui/R01 | Controller heat balance kế thừa; Team 3 reset adaptation | Policy gốc và wrapper được pin | Không gọi việc tích hợp notebook là thuật toán mới |
| R04 | Ý tưởng trim pressure của teammate, được nhóm thích nghi để giữ modeled flow mọi zone | Raw audit đủ 5 cặp, mean giảm 0.1213676536% so R01 | Gain nhỏ trên DEV-SMALL, chưa chứng minh tổng quát hóa hoặc leaderboard |
| R05 | Xếp hạng phương án theo fan cost sau trim để đồng nhất giá đánh giá và action thực thi | Controller, flag-off parity tests, user-run unit evidence | Đóng góp triển khai và giả thuyết có thể kiểm chứng; chưa có gain thực nghiệm |
| Audit/report | Pin gói gốc, hash từng arm, kiểm counter/gates, phân rã reward, report từ verified evidence | Unit checks gồm synthetic audit → reporter; static review | Đóng góp vào khả năng tái lập và kiểm chứng; không trực tiếp đổi controller/score |

Nguồn/AI: [provenance](research/nmindui_20261209/PROVENANCE.json). Có Codex hỗ trợ
implementation, review, fixture, packaging và docs. Nhóm phải tự hiểu và giải
thích phương pháp. Không gán vai A/B/C thành giờ công cá nhân chưa được đo.

## Việc độc lập có thể tiếp tục khi chờ Kaggle

| Vai | Việc làm được ngay | Sản phẩm và điểm dừng |
| --- | --- | --- |
| A | Đọc `pressure_trim.py`, `rank_trim.py`, viết giải thích vì sao giá fan trước trim có thể xếp sai thứ tự; chỉ rõ thermal term và observer kế thừa | Mô tả công thức/giả thuyết và ví dụ giải thích được ghi là minh họa, không số benchmark |
| B | Bảo quản package frozen, làm theo audit guide, rà source và input binding | Chờ r05-summary.json/r05-results.zip để audit; không dựng baseline từ run khác |
| C | Viết phần phương pháp, nguồn gốc, protocol, giới hạn và bảng kết quả trống | Điền số R04 từ audit đã có; mọi ô R05 để PENDING, không giả lập gain |

Codex đã chuẩn bị bảng này, lịch sử và biên bản unit. Chưa cần thêm local run,
Ollama, quét hyperparameter hoặc controller R06 trong lúc R05 chưa có kết quả.

## Đọc kết quả R05 mà không thay tiêu chí sau khi thấy số

1. Audit không đủ/không khớp: INCONCLUSIVE; giữ raw files, xử lý lỗi bằng chứng.
2. Đủ bộ nhưng không đổi rank: KEEP_R04; xem phạm vi activation, không gọi R05 tốt hơn.
3. Đổi rank nhưng không qua gate gain/regression/comfort: KEEP_R04; trình bày
   cả ca cải thiện lẫn suy giảm. Chưa xác định nguyên nhân chỉ từ tổng metric.
4. Đạt cả sáu gate: ELIGIBLE_FOR_REVIEW; A xem tradeoff từng ca, B kiểm pins và
   nguồn, C xuất bảng/ảnh; gateway/leaderboard và quyết định phát hành riêng.

Giữ gain ≥0.1%, delta total loss mỗi ca ≤1e-7, delta weighted comfort ≤1e-6,
source/input đúng, guard=0, có trim và có đổi rank. Chưa có nhiều seed/holdout,
không tuyên bố ý nghĩa thống kê hoặc tính mới nghiên cứu chỉ từ năm ca này.

[Nhật ký](DEVELOPMENT_LOG.md) · [Bàn giao](HANDOFF_20261210.md) ·
[Báo cáo R04](research/nmindui_20261209/R04_RESULTS.md).
