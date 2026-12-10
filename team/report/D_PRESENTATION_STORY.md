# D — Cách thuyết trình đóng góp của nhóm

## Tên hướng phát triển đề xuất

**Phát triển bộ điều khiển HVAC dựa trên mô hình: bảo toàn lưu lượng và nhất
quán giữa đánh giá phương án với hành động thực thi.**

## Tiến trình thật: xây base trước, tích hợp sau

Không bắt đầu câu chuyện dự án từ nmindui. Git ghi nhận nhóm xây base riêng
trước khi tích hợp: từ 20/11 có module zone/VAV, sau đó PIDwater, PI và
anti-windup, đón đầu 60 phút; ngày 26/11 có nhánh B Ridge và diagnostics.
Đến 09/12 mới xuất hiện commit tích hợp nmindui R01. Ngày 10/12 phát triển
R04/R05 và pipeline audit/report trên nhánh controller này.

| Giai đoạn | Bằng chứng Git | Cách diễn đạt |
| --- | --- | --- |
| Base zone/control | 62b0dde, e3dc6fc, 5b1fef1, 98b858e, 56d2329, e2c9ae5 | Nhóm tự phát triển lớp điều khiển zone trên starter kit, PI/anti-windup và đón đầu |
| Base ML/diagnostics | 429e234 | Nhóm xây Ridge baseline và chẩn đoán; không suy rằng Ridge đã điều khiển online |
| Tích hợp tham khảo | 3ed9a1a, 09/12 | Sau giai đoạn base, nhóm tích hợp controller nmindui V2 thành R01 |
| Phát triển hiện tại | 375cc6d, e38b916 | Nhóm phát triển trim bảo toàn modeled flow và ranking sau trim trên R01 |

Phân biệt **tiến trình dự án** với **nguồn gốc code controller đang đánh giá**.
Base A/B có trước và có đóng góp riêng; R01 hiện tại kế thừa nmindui, không
được mô tả là toàn bộ logic base A/B đã hợp nhất vào R01. R04/R05 phát triển
trên R01; Ridge chưa có bằng chứng được tích hợp online. Các hướng cũ có thể
được giữ như nhánh thử nghiệm hoặc nguồn bài học, không phải tất cả đều đã
nằm trong notebook hiện tại. Không cộng các gain từ trial khác nhau.

## Câu mở đầu có thể dùng

> Ban đầu nhóm tự xây dựng base điều khiển zone và pipeline mô hình/đánh giá
> trên starter kit: nghiên cứu PID, phát triển PI có anti-windup, đón đầu
> theo lịch và thử mô hình Ridge. Sau giai đoạn đó, nhóm khảo sát và tích hợp
> controller heat-balance nmindui thành một nhánh tham khảo. Từ nhánh này,
> nhóm phát triển trim áp suất có ràng buộc lưu lượng và ranking theo chi
> phí sau trim, rồi kiểm chứng bằng đối chứng theo cặp và audit kết quả.

Nói nguồn starter kit khi giới thiệu base; nói nguồn nmindui lúc chuyển sang
giai đoạn tích hợp. Không cần mở đầu bằng câu “nhóm chỉ kế thừa”, cũng không
bỏ attribution. Vai A/B/C mô tả phân công; từng người nói đúng phần trực tiếp
làm/đọc/kiểm. Không gọi đây là ML/RL mới hoặc tối ưu toàn cục chưa chứng minh.

## Mạch trình bày 8–10 phút

| Slide | Thông điệp | Bằng chứng nên đưa |
| --- | --- | --- |
| 1. Bài toán và tiến trình phát triển | Base A/B tự xây → khảo sát/tích hợp nmindui → R04/R05 | Timeline commit; nêu starter kit và attribution ở đúng giai đoạn |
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

> Từ giai đoạn xây base đến tích hợp và phát triển nhánh tham khảo, nhóm đã bổ sung trim có
> ràng buộc lưu lượng, xây dựng ranking theo chi phí sau trim và tạo quy trình
> kiểm chứng tái lập. R04 đã có mức giảm loss nhỏ trên bộ phát triển; R05 đã
> được đối chứng và audit nhưng không vượt baseline, nên nhóm giữ R04. Nhóm phân biệt rõ phần kế thừa, phần phát triển và phạm vi
> bằng chứng, thay vì coi tích hợp hoặc unit test là cải thiện chất lượng.

Tài liệu chuẩn bị: [thuật toán A](A_ALGORITHM_EXPLANATION.md),
[phương pháp B](B_EXPERIMENT_METHOD.md), [report C](C_REPORT_DRAFT.md),
[bảng đóng góp](../CONTRIBUTION_EVIDENCE.md),
[kết quả R04](../research/nmindui_20261209/R04_VERIFIED_RESULTS.json).
