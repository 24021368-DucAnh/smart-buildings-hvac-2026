# D — Cách thuyết trình đóng góp của nhóm

## Tên hướng phát triển đề xuất

**Phát triển bộ điều khiển HVAC dựa trên mô hình: bảo toàn lưu lượng và nhất
quán giữa đánh giá phương án với hành động thực thi.**

Đây là cách diễn đạt sát phần đã làm, không đổi tên cho việc tích hợp thành
thuật toán mới. Nhóm kế thừa nmindui, phát triển R04/R05 có chủ đích và dùng
đối chứng/audit để đánh giá. Đừng gọi là mô hình ML/RL mới, tối ưu toàn cục,
thuật toán robust đã chứng minh hay state of the art. Không hứa một cách kể
sẽ bảo đảm điểm cao; nội dung cần được nhóm hiểu và bảo vệ trước câu hỏi.

## Câu mở đầu có thể dùng

> Nhóm chọn phát triển trên một bộ điều khiển heat-balance có sẵn, thay vì
> coi tích hợp notebook là đóng góp chính. Nhóm tập trung vào hai vấn đề:
> giảm áp suất quạt mà vẫn giữ lưu lượng mô hình cho mọi zone, và làm cho
> chi phí dùng để chọn phương án phản ánh áp suất sau trim sẽ thực thi.
> Chúng em xây dựng các biến thể tách biệt, đối chứng trên cùng kịch bản và
> kiểm bằng chứng từng lượt để phân biệt cải thiện thật với thay đổi phần mềm.

Cần nói ngay nguồn nmindui V2 và starter kit. Không đợi đến slide cuối mới
nhắc kế thừa. Tên vai A/B/C mô tả phân công; từng người nói đúng phần mình
đã trực tiếp làm/đọc/kiểm, không tự gán công việc Codex hay teammate làm.

## Mạch trình bày 8–10 phút

| Slide | Thông điệp | Bằng chứng nên đưa |
| --- | --- | --- |
| 1. Bài toán và nền kế thừa | Comfort, cost và carbon là mục tiêu phối hợp; R01 là baseline đã tích hợp | Sơ đồ observation→controller→action; ghi nmindui/starter kit |
| 2. Vấn đề cụ thể | AHU còn dư damper có thể giảm pressure; R04 cũ xếp hạng trước trim nhưng thực thi sau trim | Hai vị trí ranking/trim trong code, không nói baseline hoàn toàn sai |
| 3. R04 và ràng buộc vật lý | Giảm pressure phải bù damper ở mọi zone | q=d×qmax×sqrt(P/P_design), công thức P_new và chứng minh một dòng |
| 4. R05 và giả thuyết | Tính fan cost sau trim trước argmin và so OFF có thể đổi plan thắng | Ví dụ A/B được ghi rõ là minh họa; phần code thay đổi ngắn |
| 5. Phương pháp kiểm chứng | Cùng source/input, 5 cặp×8640, tách software test và performance | Protocol, source pins và sáu gate; không khoe số test thay cho gain |
| 6. Kết quả | R04 có gain nhỏ nhưng đã audit; R05 chờ hoặc điền kết quả thật | Bảng đủ năm ca và mean; nêu comfort/gas tradeoff, status audit |
| 7. Đóng góp và giới hạn | Có thuật toán thích nghi cụ thể, có pipeline tái lập, có kết quả âm/dương minh bạch | Bảng kế thừa/tự phát triển/bằng chứng; DEV-SMALL không là leaderboard |

A có thể trình bày slide 1–4, B slide 5 và provenance, C slide 6–7 và hạn chế;
đổi vai theo năng lực thực tế. Người nào cũng cần giải thích được toàn chuỗi
R01→R04→R05 và vì sao không công bố gain khi chưa đủ bằng chứng.

## Cách nói để làm rõ giá trị mà không phóng đại

| Câu dễ gây hiểu nhầm | Câu chính xác và bảo vệ được |
| --- | --- |
| Chúng em tự làm một controller hoàn toàn mới | Chúng em kế thừa controller nmindui và phát triển hai can thiệp cụ thể, có baseline/flag để kiểm chứng |
| Tích hợp nhiều notebook là cách tiếp cận mới | Tích hợp là bước tạo nền; đóng góp kỹ thuật được chỉ ra bằng module, công thức và đối chứng |
| R04 giữ nguyên mọi điều kiện nhiệt | R04 bảo toàn modeled flow từng zone tại cùng trạng thái; trajectory và gas cost vẫn có thể đổi |
| Chúng em đã cải thiện điểm Kaggle | R04 giảm mean loss DEV-SMALL 0.1213676536% so R01; chưa xác minh điểm leaderboard |
| R05 chắc chắn tốt hơn vì proxy đúng hơn | R05 kiểm giả thuyết nhất quán scoring/execution; hiệu quả reward phải chờ đối chứng |
| Bộ test chứng minh thuật toán tối ưu | Unit test kiểm hành vi phần mềm và các invariant trên fixture; benchmark mới đo loss |
| Chúng em chứng minh tính mới nghiên cứu | Nhóm có đóng góp triển khai/thích nghi và kiểm chứng trong phạm vi đồ án; chưa có khảo sát đủ để tuyên bố novelty nghiên cứu |

## Khi thầy hỏi: giảm 0.121% có ít quá không?

Có, đây là gain nhỏ và tập trung chủ yếu ở Fairbanks. Nhóm không lấy con số
này để chứng minh chất lượng tổng quát. Giá trị báo cáo là xác định can thiệp,
chứng minh ràng buộc flow ở mô hình, đo đủ cả năm ca và công khai tradeoff
comfort/gas. R05 là bước đặt giả thuyết tiếp theo để xem sửa ranking có đem
lại lợi ích thêm hay không. Nếu không, phải giữ R04 và trình bày kết quả âm.

Để thuyết phục hơn, cho thầy nhìn được: code diff can thiệp ở đâu, invariant
được kiểm thế nào, baseline nào, bộ ca nào, và lý do kết luận theo gate. Không
thay metric hay đổi baseline sau khi xem số, không chỉ chọn ca tốt nhất.

## Cách cập nhật khi có R05

- Chưa có export/audit: nói đang đánh giá; để nguyên PENDING, không dùng ảnh
  minh họa như kết quả thật và không lấy R04 của trial cũ điền baseline mới.
- VERIFIED + KEEP_R04: nêu rank có đổi hay không, các ca tốt/xấu và gate không
  đạt. Một giả thuyết không được dữ liệu hỗ trợ vẫn là kết quả nghiên cứu có ích.
- VERIFIED + ELIGIBLE_FOR_REVIEW: điền gain và từng gate từ audit, chỉ kết luận
  trên DEV-SMALL; kiểm gateway/leaderboard và quyết định phát hành là bước riêng.
- INCONCLUSIVE: giải thích thiếu/sai bằng chứng gì; chưa kết luận hiệu quả R05.

## Câu kết có thể dùng ở trạng thái hiện tại

> Đóng góp của nhóm là phát triển có kiểm soát từ baseline: bổ sung trim có
> ràng buộc lưu lượng, xây dựng ranking theo chi phí sau trim và tạo quy trình
> kiểm chứng tái lập. R04 đã có mức giảm loss nhỏ trên bộ phát triển; R05 đang
> được đánh giá. Nhóm phân biệt rõ phần kế thừa, phần phát triển và phạm vi
> bằng chứng, thay vì coi tích hợp hoặc unit test là cải thiện chất lượng.

Tài liệu chuẩn bị: [thuật toán A](A_ALGORITHM_EXPLANATION.md),
[phương pháp B](B_EXPERIMENT_METHOD.md), [report C](C_REPORT_DRAFT.md),
[bảng đóng góp](../CONTRIBUTION_EVIDENCE.md),
[kết quả R04](../research/nmindui_20261209/R04_VERIFIED_RESULTS.json).
