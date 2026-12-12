# Đọc kết quả

Mỗi ca có 8.640 quyết định, mỗi bước 5 phút. Loss của ca là âm tổng reward chia số bước. Lấy trung bình đều năm ca. Tỷ lệ giảm bằng 100 × (1 − mean ứng viên / mean đối chứng). Mức giảm dương là tốt. Δcomfort dương nghĩa là phạt tiện nghi tăng.

| Mốc | Mean loss | Mức giảm của R30 so với mốc |
|---|---:|---:|
| R04 | 0,0113176054 | 0,9409% |
| R20 | 0,0112864108 | 0,6671% |
| R26C | 0,0112457588 | 0,3080% |
| R28C | 0,0112233949 | 0,1094% |
| R30 | 0,0112111189 | — |

| Ca | Giảm so R20 | Δcomfort so R20 × 10⁶ | Giảm so R28C |
|---|---:|---:|---:|
| Fairbanks | 0,8323% | −87,268 | −0,00127% |
| Denver | 0,3375% | +0,138 | 1,7043% |
| Phoenix | −0,1773% | +2,223 | 0% |
| Atlanta | 0,1525% | −1,457 | 0% |
| Singapore | 0,1527% | −4,703 | 0% |

[Đối chứng](R30_COMPARISON.json) tại 827b099 gồm 25 lượt, 216.000 bước, tổng thời gian thực 3.588,078 giây và tổng CPU 13.437,047 giây. [Phân tích theo ngày](R30_PHASES.json) dùng 29 ngày đủ bước mỗi ca. Riêng Denver, lợi ích tích lũy so R28C giảm từ 0,53489 xuống 0,00187 khi bỏ ngày tốt nhất. Chỉ dùng DEV đã quan sát, chưa kiểm tra khả năng tổng quát hóa.

Để xét tiếp, mean loss phải giảm ít nhất 0,1% so với cả R04 và R20, không tăng so R26C và R28C. Từng ca so mỗi mốc phải có Δloss ≤ 10⁻⁷ và Δcomfort ≤ 10⁻⁶, cơ chế bảo vệ phải kích hoạt trên tập, không có fallback. Phoenix vượt ngưỡng comfort so R04, R20 và R26C. Fairbanks vượt ngưỡng loss so R28C. Vì vậy quyết định là KEEP_R04.

[Đợt R01/R04](R04_VERIFIED_RESULTS.json) và [đợt R04/R05](R05_RESULTS.json) là hai phép đo riêng. [R27](R27_COMPARISON.json) dùng đối chiếu hash các chuỗi reward lịch sử. NOT_RUN trong [manifest M50](M50.manifest.json) phản ánh lúc đóng gói trước đối chứng, không phải kết quả đánh giá Kaggle. Các tệp tổng hợp không chứa log thô và không thay cho một lần audit độc lập.
