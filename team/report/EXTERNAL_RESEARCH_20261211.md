# Nghiên cứu nguồn ngoài và quyết định phát triển — 11/12/2026

## Điều đã biết, điều chưa chứng minh

R04 vẫn là baseline. Người dùng báo R15/M29 đạt displayed score **0.00952**,
cùng mức hiển thị của R04; goal0.00938 chưa đạt. [Version M29 được cung cấp](https://www.kaggle.com/code/dxngcm/team3-r15-recoveredpulse-m29?scriptVersionId=381130148).
Source notebook remote M29 chưa đối chiếu độc lập với bản local. Không suy rằng
hai score đã làm tròn bằng nhau thì hiệu ứng chính xác bằng0.

Phần điều khiển nền hiện chủ yếu đến từ nmindui. R04 bổ sung all-zone
flow-preserving pressure trim, được đối chứng DEV với R01. Công cụ audit,
tests, packaging và phân tích là đóng góp kỹ thuật riêng; không quy chúng
thành gain leaderboard. Không nhận tính mới quốc tế hoặc tác giả cá nhân
chỉ từ commit. Code và tài liệu mốc này có Codex hỗ trợ; giờ công chưa biết.

## Notebook: đã đọc source, chưa tái lập kết quả

Một lượt đọc public API `api/v1/kernels/pull/{owner}/{slug}` không đăng nhập
đã thành công. Các nhận xét dưới đây là static inspection; không là raw audit
hay score của nhóm. Không sao chép code mới từ các nguồn chưa xác minh license.

| Nguồn đã đọc | Cơ chế quan sát trong code | Đối chiếu với nhóm và quyết định |
| --- | --- | --- |
| [nmindui V2 /376604497](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497) | API báo currentVersionNumber2; controller cell30489ký tự khớp nguyên string `nmindui_original.py` local | Chưa tìm thấy controller công khai mới hơn để tích hợp. Bản đang dùng đã kế thừa toàn controller này; không gọi tích hợp lại là cải tiến |
| [elreyleon V10 /379305987](https://www.kaggle.com/code/elreyleon/alifeofavibecoder?scriptVersionId=379305987) | Outdoor EMA24h, ngưỡng−16°C và hysteresis4K, hai bộ23constants nhưng chỉ4`LEAD_*` khác nhau | Có thể học cách conditioning theo khí hậu quan sát. Nhóm đã thử zonal/mass prestart âm; không chuyển bộ constants tác giả sang rồi nhận là thiết kế mới. Ưu tiên sau khi có chẩn đoán recovery/source rõ ràng |
| [Viet V3 /379310412](https://www.kaggle.com/code/vietnguyen1004/smart-buildings-cpu-b-occupancy-explained?scriptVersionId=379310412) | FineSearch41supply candidates cộng một candidate, tối đa6mixes; confidence xác nhận ngày vắng theo số zones | Return-air consistency đã có ở R03; adaptive empty-confirm đã có ở nhánh đồng đội R09/R13/R15. Không lập thêm cùng ý tưởng chỉ đổi tên. Refinement có giới hạn quanh nghiệm tốt nhất là hướng dự phòng; gain tác giả nêu chưa được nhóm đo |
| [Penguin Hot Loop](https://www.kaggle.com/code/penguin069/smart-buildings-hot-loop-full-nov14) /[Cold Initial](https://www.kaggle.com/code/penguin069/smart-buildings-cold-initial-prepared-nov15) | Markdown mô tả tác động reservoir accounting; Cold Initial thuộc dòng storage/loop | Không lấy điểm thấp ở trang tổng hợp làm bằng chứng tiết kiệm năng lượng thật hoặc phù hợp simulator hiện tại |
| [SB v3bugsaw](https://www.kaggle.com/code/plarmuseau/sb-v3bugsaw) | Tác giả ghi bug test, không là candidate/final | Loại khỏi danh sách bản nên transplant để tăng điểm |

License mới và score thực của các notebook ngoài nmindui **chưa xác minh**.
Nguồn nmindui/Apache-2.0 giữ theo PROVENANCE/NOTICE sẵn có; không tự áp license
đó cho notebook của người khác.

## Discussion Kaggle: đọc bài và bình luận trực tiếp

Trang [recent comments](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion?sort=recent-comments)
đã được đọc bằng trình duyệt; search index trả danh sách cũ hơn. Bảng này
ưu tiên nội dung bài thực, không suy ngày đăng tuyệt đối từ nhãn tương đối.

| Bài | Điều tác giả/host nói | Ý nghĩa đối với quyết định của nhóm |
| --- | --- | --- |
| [Online Identification Can Replace a Floor-Plan Prior /765147](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/765147) | Grey-box theo zone, prior hình học và cập nhật RLS online; không công khai code lúc cuộc thi chạy. Có giới hạn khi chuyển BOPTEST | [Paper arXiv2611.33656](https://arxiv.org/abs/2611.33656) là prior art cho identification, không phải source có thể chép ngay. Nmindui đã có học online/delay handling nên chỉ thêm RLS chung chung chưa là đóng góp |
| [Re-select or Learn? /759041](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759041) | Lớp supervisory trên controller có sẵn; profile chuyển miền kém; một số comfort rules không giúp hoặc giảm LB. Tác giả phân biệt controller riêng0.00944 với code paper | [Repo Apache-2.0](https://github.com/AsteriosPanoras/supervisory-layer-hvac) dùng để học phương pháp và ablation; không hứa transplant sẽ có0.00944. Rất sát vấn đề DEV gain không chuyển lên LB của nhóm |
| [Stop Heating an Empty Building /759104](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759104) | Lớp điều khiển trên public base, ưu tiên lịch vận hành/không sưởi khi vắng, có frost floor và cơ chế dựa trace; so sánh riêng simulator corrected/shipped | [Repo Apache-2.0](https://github.com/MorS1337/sb26-stop-heating) cho lý do ưu tiên occupancy và giảm nhiệt cấp thực. Kết quả tác giả không được cộng vào gain của nhóm; một số cơ chế trùng empty-confirm/recovery đã có |
| [Zonal /759140](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759140) | Học online theo zone, xử lý delay và slab memory; báo cả blind rounds thất bại, plant target cố định | [Repo](https://github.com/abdullahcengil/training-free-hvac-sb26) giúp thiết kế kiểm chứng. Nhóm đã xử lý delay trong inherited model, nên phải đo residual cụ thể trước khi đổi observer |
| [Reward anatomy /762743](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/762743) | Phân tích loss/comfort; bình luận báo cold scenario chi phối mean và nhiều sweep margin/precondition chỉ tác động nhỏ | Hợp với kết quả riêng: gas/carbon còn lớn, không tiếp tục grid hệ số mù. Con số bình luận là author-reported, chưa reproduce |
| [Holiday metadata /758733](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/758733) | Lịch comfort holidays rỗng dù occupancy xét ngày nghỉ; bình luận đề xuất phản ứng từ occupancy quan sát | Hướng dùng observed count có cơ sở. Không suy ngày/hidden scenario từ weather hoặc phát lại seed. Adaptive confirmation đã có trong nhánh R15 nên không làm trùng |
| [Host Updates for Round2 /761628](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/761628), [version question /760185](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/760185) | Host thông báo sửa bugs/reset LB; bài kia đặt câu hỏi version đang deploy | Đóng băng simulator SHA của từng run. Không trộn reported scores trước/sau cập nhật. Chưa kiểm độc lập source gateway deploy khớp local |

### Lỗi phantom occupants đã được kiểm đến source

Current tree có upstream commit `9567419cdb057820ea80a7ea1e0c824d00c7c944`:
`SimulationTracker.step` dùng `reward_response.total_occupancy`, không query
occupancy bằng VAV IDs. So với upstreamHEAD `1fb75606d12e016463fbc63de704967c5b2bf9d5`,
file tracker không có diff. Đây là fix có trước mốc này, không do nhóm vừa làm.

Lỗi lịch sử có thể tiêu thụ RNG và đổi trajectory chứ không chỉ log. Nhưng
source nhóm đã có fix; không dùng tiêu đề discussion để giải thích nhân quả
cho R15 không tăng LB. Gateway source/version vẫn cần kiểm riêng. Không sửa
official simulator hoặc viết lại receipt lịch sử.

## SciSpace: áp dụng nguyên lý, kiểm điều kiện dữ liệu

- [DCount](https://scispace.com/papers/dcount-a-probabilistic-algorithm-for-accurately-3xaaz426y0): disaggregate tổng số người bằng sensor evidence ở từng phòng. Paper có CO2/PIR và cấu trúc building; không chứng minh tổng count một mình định vị được người. Không giả định simulator cung cấp các sensor này.
- [Non-Intrusive Techniques](https://scispace.com/papers/non-intrusive-techniques-for-establishing-occupancy-related-2fto6m9yvr): khai thác sensor BMS để suy mẫu occupancy và đổi schedule. Chi tiết data/history chưa đủ trong extract để reproduce; không chuyển con số tiết kiệm sang Kaggle.
- [Latent-Force Thermal Model](https://scispace.com/papers/modeling-the-thermal-dynamics-of-buildings-a-latent-force-dmeme3q85c): grey-box cộng residual học từ dữ liệu là cơ sở nghiên cứu model mismatch, không chứng minh controller transfer không cần calibration.

SciSpace search/extract đã chạy; chưa huấn luyện hoặc reproduce các paper.
Không gọi R18 là DCount implementation. R18 giữ classifier nhiệt sẵn có,
chỉ nghiên cứu vòng đời state khi có người quay lại.

## Hướng chọn: kiểm R18 trước, không tổ hợp mọi thứ

R18 là candidate riêng trên R04, chưa có score. Khi count tăng sau một lần
giảm, R04 khóa suy luận departures đến khi building có hai count0 liên tiếp.
R18 xóa toàn ledger và release flags tại đúng delayed return event, rồi cho
các departures mới đi qua classifier cũ. Không thả zone ngay khi có return;
không giữ credit cũ để giả định phòng đã trống. Classifier vẫn có thể sai.

Đây là giả thuyết có thể bác bỏ: nếu afternoon release không kích hoạt,
không giảm gas/weightedloss, hoặc tăng comfort vượt gate, dừng. Không dùng
rearm-events đơn thuần làm activation. Các R18 unit tests đã kiểm target
release sau departure mới; chưa kiểm hiệu quả trong mô phỏng thật.

Sau R18, hướng dài hơn là occupancy uncertainty + thermal evidence và
supervisor theo khả năng hồi nhiệt. Trước khi code cần kiểm sensing/identifiability,
confidence calibration và cost của false vacancy. Nhánh dự phòng đơn giản hơn
là adaptive operating-point refinement. Chưa thiết kế/triển khai hai hướng này.

Muốn chứng minh đóng góp khi đổi upstream: giữ2×2 đối chứng
`old upstream`, `old+team`, `new upstream`, `new+team`. Gain do upstream và
gain do module nhóm tính riêng trên cùng cases/seed/runtime. Nếu module
nhóm không giúp trên base mới, ghi nhận đúng kết quả thay vì ép tích hợp.

Đọc [handoff](../HANDOFF_R18_20261211.md) để chạy tiếp; không mở full tự động
chỉ vì tests pass hoặc paper bên ngoài báo gain.
