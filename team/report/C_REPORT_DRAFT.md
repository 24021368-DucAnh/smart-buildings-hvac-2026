# C — Bản nháp phương pháp và kết quả cho report

Bản kỹ thuật để nhóm đọc, kiểm và viết báo cáo của mình. Phần R04 lấy từ raw
audit đã xác minh; R05 đã có audit VERIFIED với quyết định KEEP_R04. Bản này liên kết report số đầy đủ của R05. Chưa có điểm leaderboard hoặc đánh giá nhiều seed được xác minh.

## 1. Bài toán và cách tiếp cận

**Tiến trình trước R01:** nhóm đã xây base A/B trên starter kit trước khi
nhập nmindui: điều khiển zone, PIDwater, PI/anti-windup, đón đầu và Ridge
baseline/diagnostics (Git 20–26/11). Đến 09/12 nhóm tích hợp nmindui R01,
rồi 10/12 phát triển R04/R05. Phần dưới mô tả nhánh controller hiện tại,
không phải toàn bộ lịch sử bắt đầu từ nmindui. Không suy rằng mọi thành phần
base A/B hoặc Ridge đã được đưa vào R01/R04/R05. [Timeline và commit](D_PRESENTATION_STORY.md).


Bài toán là điều khiển HVAC theo bước thời gian, phối hợp AHU, phân phối khí
đến zone và hệ nước nóng nhằm cân bằng comfort, energy cost và carbon theo
reward cuộc thi. Nhóm sử dụng controller heat-balance của nmindui V2 làm nền,
giữ observation/action và simulator/reward của starter kit. R01 thêm reset
adaptation. Vì vậy, việc tích hợp notebook không được trình bày như thuật toán
mới do nhóm sáng tạo từ đầu.

Nhóm phát triển R04 từ ý tưởng giảm pressure: tăng damper tương ứng để giữ
modeled flow của tất cả zone cùng AHU. R05 kiểm tra giả thuyết tiếp theo: khi
plan sẽ được trim trước thực thi, fan cost dùng để chọn plan nên tính ở
pressure sau trim. Sự thay đổi tập trung vào ranking trước argmin/OFF; observer,
thermal equations, grid và trọng số surrogate được kế thừa. Cách hiện thực và
chứng minh đại số xem [phần A](A_ALGORITHM_EXPLANATION.md).

## 2. Phương pháp đánh giá

Đối chứng theo năm cặp building/weather cố định của DEV-SMALL. Mỗi policy chạy
8640 bước, tổng 10 arm; cùng source snapshot/input/scorer/runtime trong mỗi
trial. R04 so R01 và R05 so R04 là hai trial khác nhau. Không ghép baseline
khác snapshot. Loss mỗi ca là abs(total_reward/8640), mean lấy trung bình đều
năm ca. Báo cáo thêm weighted comfort/cost/carbon, simulator energy costs,
carbon, activation counter, source hashes và wall/CPU time khi có trong export.

Ngưỡng được khóa trước khi đọc R05: mean loss giảm ít nhất 0.1%, delta total
loss mỗi ca không vượt 1e-7, delta weighted comfort mỗi ca không vượt 1e-6,
source/input hợp lệ, guard=0, có trim và có đổi rank. Bằng chứng từng arm được
hash-bound, strict assembly và audit trước khi ghi VERIFIED. [Protocol B](B_EXPERIMENT_METHOD.md).

Unit test là lớp kiểm phần mềm riêng: user đã chạy 73 passed, 1 skipped,
47 subtests passed trên tám file được chọn. Test bị skip cần nbformat. Không
sử dụng số passed như bằng chứng reward tốt hơn hoặc gateway chạy thành công.

## 3. Kết quả đã có — R04 so R01

Nguồn duy nhất cho bảng: [R04_VERIFIED_RESULTS.json](../research/nmindui_20261209/R04_VERIFIED_RESULTS.json),
VERIFIED, đủ 10 arm và cả năm gate đạt. Bảng làm tròn khi trình bày; tính gain
bằng số đầy đủ trong JSON, không lấy hiệu các ô đã làm tròn.

| Kịch bản | Loss R01 | Loss R04 | Delta R04−R01 | Delta comfort |
| --- | ---: | ---: | ---: | ---: |
| building_train_1/fairbanks_1 | 0.0424120845826 | 0.0423486839916 | -6.34005909652e-05 | +7.89721982781e-08 |
| building_train_2/denver_8 | 0.00366090481305 | 0.00365700754432 | -3.89726872662e-06 | +2.1397240049e-09 |
| building_train_4/phoenix_8 | 0.00119374209266 | 0.00119266194597 | -1.0801466858e-06 | -2.74627941129e-09 |
| building_train_5/atlanta_6 | 0.00402285523528 | 0.00402255013218 | -3.0510310454e-07 | -4.38869405011e-11 |
| building_train_7/singapore_6 | 0.00536720336275 | 0.00536712345549 | -7.99072613182e-08 | +2.93658659858e-10 |

Mean loss R01 **0.011331358017268317**, R04 **0.011317605413919627**;
gain tương đối **0.1213676536%**. Cả năm ca giảm total loss. Comfort tăng nhỏ
ở Fairbanks/Denver/Singapore, tối đa khoảng 7.89722e-8, nằm dưới gate 1e-6.
Giảm loss chủ yếu từ cost/carbon; tổng gas cost năm ca tăng khoảng 0.235252
đơn vị chi phí simulator. Nêu rõ tradeoff này thay vì mô tả comfort/gas đều giảm.

Phần lớn độ giảm absolute loss đến Fairbanks. Mean tốt hơn không chứng minh
mọi khí hậu được lợi cùng mức; chưa có kiểm định ý nghĩa thống kê. Modeled fan
Wh không phải electricity meter; flow invariant tại cùng trạng thái không
đảm bảo thermal trajectory giống hệt sau 30 ngày.

## 4. R05 so R04 — đã audit, giữ R04

**VERIFIED · KEEP_R04**. Mean loss R04=0.011317605897921718,
R05=0.011318219267071088; loss tăng0.0054196016%, không đạt gain≥0.1%.
Fairbanks/Denver vượt gate per-case regression; Phoenix/Atlanta tốt hơn,
Singapore xấu hơn rất nhỏ nhưng trong ngưỡng.

| Ca | Loss R04 | Loss R05 | Delta R05−R04 | Loss tương đối | Kết luận |
| --- | ---: | ---: | ---: | ---: | --- |
| building_train_1/fairbanks_1 | 0.0423486839916 | 0.0423527949124 | +4.11092077802e-06 | +0.00970732% | Xấu hơn, vượt gate |
| building_train_2/denver_8 | 0.00365700996433 | 0.00365749898978 | +4.89025444915e-07 | +0.01337228% | Xấu hơn, vượt gate |
| building_train_4/phoenix_8 | 0.00119266194597 | 0.00119234316762 | -3.18778354456e-07 | -0.02672831% | Tốt hơn |
| building_train_5/atlanta_6 | 0.00402255013218 | 0.00402132858762 | -1.22154456053e-06 | -0.03036742% | Tốt hơn |
| building_train_7/singapore_6 | 0.00536712345549 | 0.00536713067793 | +7.22243890389e-09 | +0.00013457% | Xấu hơn rất nhỏ, trong gate |

R05 đổi1948winners,trim4176→6015,off_to_on=0. Weighted comfort tổng giảm
0.3048645998 nhưng cost+carbon tăng0.3313622684, nên total loss tăng. Đây là
bằng chứng proxy nhất quán hơn chưa đảm bảo reward tốt hơn; chưa quy một
nguyên nhân duy nhất từ bảng aggregate. Giữ R04, không promote R05.

[Bằng chứng, thành phần, plots và source caveat](../research/nmindui_20261209/R05_RESULTS.md).
Summary dùng audit được copy từ ZIP user gửi, không independently downloaded;
raw receipt/source/input bindings vẫn được verifier kiểm. Không là leaderboard.

## 5. MPC tối ưu chuỗi vận hành — R22

R22 dùng mô hình từng phòng để dự báo 12 bước, tương đương 60 phút. Bộ tìm
kiếm CEM thử các chuỗi áp suất, nhiệt độ gió cấp, hồi lưu và mức dự phòng
trong dải nhiệt. Mỗi chuỗi gồm ba khối 20 phút. Controller chỉ thực hiện lệnh
đầu rồi tính lại khi có quan sát mới. Mô hình và suy luận occupancy được giữ
như R04; các lần dự báo thử không cập nhật learner thật.

Hàm mục tiêu cộng chi phí gió, làm lạnh, reheat, bơm và thiếu comfort qua
cả quãng. Phần tích nhiệt còn thiếu so với reference được tính thêm vào cuối
quãng. Đây là chi phí mô hình, chưa phải reward chính thức hay số năng lượng
đo được. Cách làm tham khảo tổng quan MPC của Drgoňa và cộng sự (2020),
DOI 10.1016/j.arcontrol.2020.09.001, và CEM trong code PETS của Chua.

| Ca, mỗi policy 8640 bước | Thay đổi loss | Thay đổi phạt comfort | Thay đổi phạt cost | Thay đổi phạt carbon |
| --- | ---: | ---: | ---: | ---: |
| Fairbanks | −0,0530% | −3,86e-5 | +7,17e-6 | +9,02e-6 |
| Denver | −0,0131% | −2,99e-7 | −1,13e-6 | +9,51e-7 |

Bốn lượt đã được kiểm lại source, đầu vào và reward. Mỗi lượt có 2964 bước
có người. Hai ca đều giảm loss và comfort penalty, nhưng carbon tăng. Nhóm
dừng để ưu tiên kiểm lại cách biểu diễn mục tiêu tối ưu, chưa kết luận R22
kém ở mọi khí hậu. Không có mean năm ca và chưa nộp R22 lên Kaggle.
[Bằng chứng R22](../research/nmindui_20261209/R22_RESULTS.json).

## 6. Thảo luận và giới hạn

Đóng góp hiện có gồm phép trim có ràng buộc mọi zone, triển khai ranking khớp
pressure sau trim và pipeline evidence có khả năng audit/tái lập. Bằng chứng
reward hiện chỉ hỗ trợ R04 trên DEV-SMALL. Nếu R05 không qua gate, vẫn ghi rõ
giả thuyết, thay đổi, protocol và kết quả âm; giữ R04. Nếu qua gate, chỉ kết
luận trên suite đã đánh giá và chuyển review. Không tự tuyên bố state of the
art, cải thiện leaderboard, tính mới nghiên cứu hoặc tổng quát hóa chưa đo.

Chưa có holdout/multiple-seed evaluation, phân tích robustness rộng, điểm Kaggle hoặc human release signoff. Không lấy mục tiêu loss trong
provenance làm kết quả nhóm đã đạt. Cần thêm bằng chứng nếu muốn mở rộng kết luận.

## 7. Nguồn và công cụ hỗ trợ

Starter kit chính thức và nmindui V2 được giữ attribution Apache-2.0; source,
revision và hash tại [PROVENANCE.json](../research/nmindui_20261209/PROVENANCE.json).
Codex hỗ trợ hiện thực, review, fixture, packaging, audit/report tooling và bản
nháp kỹ thuật. Nhóm tự kiểm, giải thích và hoàn thiện báo cáo; giờ công cá nhân
chưa có dữ liệu, không điền suy đoán. Vai A/B/C là phân công sản phẩm công việc,
không phải bằng chứng mỗi người đã trực tiếp viết toàn bộ file tương ứng.

## Checklist trước khi nộp báo cáo

- [ ] A diễn giải được công thức trim, floor, max damper và ranking/OFF.
- [x] B-scope audit đủ 10 arm, ghi nguyên quyết định/gates; summary từ ZIP, không tải độc lập.
- [x] Bảng đã điền từ audit VERIFIED, hai ảnh đã kiểm; đây là thao tác công cụ có AI hỗ trợ, không xác nhận cá nhân C trực tiếp làm.
- [ ] Ghi đúng nguồn, AI hỗ trợ, đóng góp và giờ công đã biết.
- [ ] Tách DEV-SMALL, unit tests, gateway và leaderboard thành các bằng chứng riêng.
- [ ] Bỏ mọi câu về R05 gain nếu không có audit hỗ trợ; trình bày kết quả âm nếu có.
