# C — Bản nháp phương pháp và kết quả cho report

Bản nháp phần phương pháp và kết quả để nhóm ghép vào báo cáo chung. R04 và
R05 đã có đối chứng đủ năm ca. R22 và R23 mới có hai cặp kết quả đầy đủ ở
Fairbanks và Denver. R23/M43 đã nộp Kaggle, đang chờ điểm. Các số dưới đây là
kết quả mô phỏng local; chưa đánh giá nhiều seed.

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

## 5. Tối ưu chuỗi điều khiển bằng MPC (R22)

R04 chọn operating point cho bước kế tiếp trên một tập cấu hình định sẵn.
Nhóm thử R22 để xét cả ảnh hưởng của lệnh hiện tại lên nhiệt độ trong 60 phút
tới. Thuật toán CEM tìm chuỗi pressure, supply-air setpoint và recirculation,
chia thành ba đoạn 20 phút. Mỗi lần ra quyết định, controller thực thi lệnh
đầu rồi tính lại khi nhận observation mới. Mô hình nhiệt từng phòng, bộ học
online và vòng nước nóng được kế thừa từ R04.

Hàm mục tiêu R22 cộng chi phí điện, nhiệt cấp và độ lệch khỏi dải target qua
12 bước. Độ lệch nhiệt vẫn dùng hệ số 30.000 W/K cho mỗi phòng. Controller
còn kiểm tra comfort dự báo và lượng nhiệt bị dời sang cuối horizon. Thời
tiết, tải nhiệt và nhiệt độ nước được giữ cố định trong dự báo. Reference dùng
lệnh đầu R04 rồi tiếp tục với cấu hình AHU cố định, nên chỉ là xấp xỉ phản ứng
tương lai của R04.

Đối chứng chạy 8.640 bước cho mỗi policy ở mỗi ca. Fairbanks giảm loss
0,0530%, Denver giảm 0,0131%. Phần phạt carbon tăng ở cả hai ca; chi phí tại
Fairbanks cũng tăng. Nhóm dừng screen để thử cách xây dựng hàm mục tiêu R23.
Đây là kết quả hai ca, chưa có trung bình năm ca. Chi tiết và source snapshot
nằm trong [R22_RESULTS.json](../research/nmindui_20261209/R22_RESULTS.json).

## 6. Tối ưu expected regret theo cách chấm điểm (R23)

Khi đọc scorer, nhóm thấy comfort được tính theo mức giảm productivity trung
bình trên người. Hàm mục tiêu cũ lại cộng độ lệch nhiệt của từng phòng bằng
cùng hệ số 30.000 W/K. Hai cách tính có thể đánh giá khác nhau về lợi ích
của việc cấp thêm nhiệt.

R23 giữ mô hình và CEM của R22, thay hàm mục tiêu bằng:

    J = sum_t [0,6 * sum_z q_z * E[psi(d_z,t)]
               + a_e,t * P_e,t + a_g,t * P_g,t] + terminal_debt

Trong đó q_z là tỷ phần người ước lượng ở phòng z, P_e và P_g là công suất
điện và nhiệt ước lượng. Các hệ số a_e, a_g được suy ra từ trọng số và cách
chuẩn hóa chi phí, carbon công khai của cuộc thi. Hàm psi dùng độ lệch d
ngoài dải comfort: d/5 khi d không quá 5 K, và 1 + ((d−5)/5)^2 khi d lớn hơn
5 K. Nhóm tính kỳ vọng của hàm này dưới giả định sai số nhiệt độ Gaussian,
để chấm trực tiếp rủi ro vượt band. R04 dùng margin dựa trên sai số gần đây;
R23 tìm target trong band thật. CEM cũng tìm chuỗi ON/OFF
để giữ được những lệnh có lợi ở các bước sau.

Số người hiện tại được giữ cố định trong horizon; tỷ phần theo phòng dựa
vào capacity và departures đã suy luận. Độ bất định được ước lượng từ sai số
dự báo gần đây, chưa được hiệu chuẩn thành phân phối Gaussian thực tế.
Chi phí boiler vẫn dùng coil heat làm proxy, chưa mô phỏng đầy đủ tank.
Các giả định và công thức hệ số nằm trong
[R23_RESEARCH.md](../research/nmindui_20261209/R23_RESEARCH.md).

Bảng sau lấy từ [R23_RESULTS.json](../research/nmindui_20261209/R23_RESULTS.json).
Mỗi arm có 8.640 bước, trong đó 2.964 bước có người. Các tỷ lệ đều so với
R04 trong cùng lượt đối chứng; số âm nghĩa là thành phần loss giảm.

| Ca | Total loss | Weighted comfort | Weighted cost | Weighted carbon |
|---|---:|---:|---:|---:|
| Fairbanks | −0,1939% | −5,8166% | −0,0839% | −0,1027% |
| Denver | −0,0372% | +0,2871% | −0,0843% | −0,0248% |

Tại Denver, comfort tăng 2,0947e−7 theo giá trị tuyệt đối, nằm trong ngưỡng
đã đặt trước. Cả hai ca giảm total loss, cost và carbon. Người dùng yêu cầu
dừng sau lượt hiện tại nên nhóm kết thúc screen ở hai cặp đã hoàn tất; ca
Phoenix đang khởi chạy được dừng và giữ receipt. Chưa có mean năm ca hoặc
kết luận thay R04. Source khi chạy là c3916a8, với action guard bằng 0 ở bốn
arm đã hoàn tất. Audit kiểm lại source, đầu vào, receipt và reward trước khi
lưu kết quả.

Notebook M43 (version 1, scriptVersionId 381420745) chạy gateway thành công
trong 848,1 giây và đã được submit. Gateway dùng building_train_1/atlanta_2,
khác ca Atlanta của DEV-SMALL, nên kết quả gateway được ghi riêng. Trạng thái
lúc chốt là Notebook Running, chưa có điểm leaderboard.

Phân rã Fairbanks cho hướng nghiên cứu tiếp: R04 có 726 bước không có người
nhưng vẫn có AHU chạy, đóng góp 93,3585 vào tổng loss. 4.950 bước không có
người và tất cả AHU OFF chỉ đóng góp 0,0631. Điều này giúp ưu tiên kiểm tra
lịch preheat và phân bổ nhiệt trước giờ làm việc. Nó chưa chứng minh các
khoản năng lượng đó có thể cắt bỏ mà vẫn phục hồi comfort đúng giờ.

## 7. Thảo luận và giới hạn

Nhóm đã kiểm chứng pressure trim R04 trên đủ năm ca và ghi lại kết quả âm
của R05. R22 và R23 mở rộng sang tối ưu nhiều bước; bằng chứng hiện có mới
phủ hai khí hậu. R23 cho thấy cách xây dựng mục tiêu có thể ảnh hưởng kết quả,
nhưng chưa tách riêng lợi ích của normalization, Gaussian expectation và
chuỗi ON/OFF bằng ablation.

Mô hình dự báo còn dùng thời tiết, tải và nước nóng cố định trong horizon.
Occupancy từng phòng và độ bất định đều là ước lượng. Một kế hoạch được mô
hình chấp nhận vẫn có thể gây thiếu comfort khi thực thi. Cần hoàn tất các ca
còn lại và kiểm tra chuyển giao trước khi thay controller chính. Chưa có
holdout hoặc đánh giá nhiều seed; R23 đang chờ điểm Kaggle.

## 8. Nguồn và công cụ hỗ trợ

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
