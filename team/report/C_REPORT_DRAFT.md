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

## 5. Các thử nghiệm tiếp theo trong ngày 11/12

R09 thử xác nhận ngày vắng người sớm hơn dựa trên những lần đến đã quan sát.
R10 thử điều chỉnh biên dự phòng theo sai số dự báo, nhưng giữ biên R04 trong
một giờ đầu. Cả hai đều chạy đủ năm cặp DEV-SMALL, mỗi policy 8640 bước.

| Phương án | Mean loss R04 trong cùng trial | Mean loss candidate | Mức giảm loss | Quyết định theo gate đã khóa |
| --- | ---: | ---: | ---: | --- |
| R09 | 0.0113170808172 | 0.0112920608290 | 0.2211% | Giữ R04: comfort Fairbanks và loss Atlanta vượt ngưỡng |
| R10 | 0.0113170808172 | 0.0112951711061 | 0.1936% | Giữ R04: comfort Fairbanks, loss Atlanta/Singapore vượt ngưỡng |
| R13 | 0.0113170808172 | 0.0112826183449 | 0.3045% | Giữ R04: loss Atlanta vượt ngưỡng; mọi gate comfort đạt |
| R14 | 0.0113170808172 | 0.0113052082406 | 0.1049% | Giữ R04: loss Phoenix vượt ngưỡng; mọi gate comfort đạt |
| R15 | 0.0113170808172 | 0.0112706823751 | 0.4100% | Giữ R04 theo gate cũ: loss Phoenix/Atlanta vượt ngưỡng; mọi gate comfort đạt |

Nguồn: [R09_RESULTS.json](../research/nmindui_20261209/R09_RESULTS.json) và
[R10_RESULTS.json](../research/nmindui_20261209/R10_RESULTS.json). Đây là kết quả
mô phỏng phát triển, chưa phải điểm Kaggle. Mean tốt hơn chưa đủ để kết luận
mọi khí hậu đều tốt hơn. Các trial này cũng không chứng minh tác dụng khi ghép
R09 với R10. [R13_RESULTS.json](../research/nmindui_20261209/R13_RESULTS.json)
lưu đủ năm ca và kiểm chứng nguồn của R13.

R13 và R14 đặt hai câu hỏi tiếp theo. R13 kiểm tra phục hồi nhiệt sau một ngày
đã xác nhận vắng người sớm. R14 kiểm tra liệu cấp nhiệt trước cho từng phòng
có giúp AHU nghỉ ở bước sau mà tổng chi phí thấp hơn không. R13 và R14 đã có kết quả đầy đủ ở bảng trên. Trong ca Fairbanks, tổng phạt comfort của R13 thấp hơn
R04 khoảng 0.1084 đơn vị reward; riêng ngày 17/1 giảm khoảng 0.1029. Cùng ngày
đó R09 từng làm comfort xấu hơn R04. Kết quả này ủng hộ giả thuyết phục hồi
trên ca đã thử, chưa chứng minh lợi ích ở tình huống khác.

Với R14, mô hình hiện có dự báo nhiệt độ sau hành động đầu tiên, rồi dự báo
thêm một bước khi AHU tắt. Thuật toán tính ngược khoảng nhiệt độ cần đạt cho
từng phòng ở bước đầu. Nếu không có khoảng khả thi, bỏ phương án đó. Nếu có,
so tổng chi phí dự báo của hai bước với hai hành động R04 dự báo, đồng thời
kiểm tra nhiệt độ cả hai bước. Khi chạy thật, policy tính lại ở mỗi bước;
không ép tắt AHU khi dữ liệu mới cho thấy không phù hợp.

Đây là tìm kiếm hai bước trong 10 phút, chưa phải MPC tối ưu trên cả buổi
hoặc cả ngày. Công thức còn giữ tải và thời tiết không đổi, chưa mô tả đầy đủ
năng lượng nạp bồn nước. Tổng quan của Drgoňa và cộng sự (2020), các mục 2.2.7,
2.2.8 và 7, cho thấy cần xét thời gian dự báo, trạng thái tích nhiệt và sai số
mô hình. Bài này giúp xác định giới hạn phương pháp; không cung cấp mức gain
có thể chuyển thẳng sang cuộc thi.

R14 chọn 82 phương án cấp nhiệt rồi dự kiến nghỉ: 44 ở Denver, 38 ở Phoenix.
Denver giảm loss, Phoenix tăng loss; ba ca còn lại giữ nguyên. Tổng chi phí
năng lượng đo được của năm ca tăng khoảng 0.6432 đơn vị chi phí, carbon tăng
khoảng 2.3778 theo đơn vị export chính thức. Phần giảm loss đến chủ yếu từ
comfort. Vì vậy không gọi kết quả này là tiết kiệm năng lượng thực đo.
[R14_RESULTS.json](../research/nmindui_20261209/R14_RESULTS.json) lưu số đầy đủ.

R15 ghép phần phục hồi của R13 với phần quyết định trong giờ sử dụng của R14.
Dù hai cơ chế tác động trực tiếp ở các thời điểm khác nhau, chúng vẫn làm đổi
nhiệt độ và dữ liệu mà mô hình học được. Cần chạy bản ghép riêng; không cộng
hai mức gain trong bảng. R15/M29 đã chạy đủ năm ca và giảm mean loss 0.4100%.
Đây là mean tốt nhất trong năm bản thử mới của sprint, nhưng Phoenix và
Atlanta vẫn tăng loss so với R04. Vì vậy bản ghép chưa qua gate cũ; nhóm ưu
tiên đưa M29 đi chấm Kaggle để kiểm tra thêm. Version 1 đã được nhận lúc
13:24 ngày 11/12; sau đó được chấm xong và hiển thị 0,00952 như R04.
[Bằng chứng R15](../research/nmindui_20261209/R15_RESULTS.json).
[Source và notebook R15 đã khóa](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/a8ccb8f78ca1bfd0a3fb413f934092b8c861c0ef).

![Tradeoff giữa các thành phần loss so với R04](../research/nmindui_20261209/SPRINT_TRADEOFF_20261211.png)

Mỗi điểm là trung bình đủ năm ca. Trục ngang là chênh lệch phần phạt chi phí
và carbon; trục dọc là chênh lệch phần phạt comfort. Hai phần đã nhân trọng số
chính thức; giá trị âm là ít phạt hơn. Đây không phải đồ thị kWh hay nhiệt độ.
R13 giảm phần phạt năng lượng nhỉnh hơn R15, còn R15 cải thiện comfort nhiều
hơn. Khi cộng các thành phần theo reward chính thức, R15 có mean loss thấp
nhất trong các bản được vẽ. Đồ thị chưa chứng minh lợi ích trên holdout hoặc
Kaggle.

Một khác biệt khác nằm ở hàm mục tiêu. R04 dùng tỷ lệ điện/gas cố định 1.9.
Reward chính thức cộng riêng chi phí và phát thải sau chuẩn hóa. Hệ số tương
đối vì vậy có thể đổi theo giờ và tháng. Kiểm tra công thức bằng mô hình giá
công khai và định mức Fairbanks cho tỷ lệ khoảng 1.9222 lúc 06:00 ngày
03/01/2023 và 2.3407 lúc 14:00 ngày 05/07/2023. Đây chỉ là hai phép tính đối
chiếu. Đồng hồ trong observation hiện chỉ có giờ và thứ, chưa cho biết tháng; chưa thể gọi
một controller dùng giá tháng suy đoán là tối ưu đúng reward.

Nguồn đọc thêm:

- Drgoňa et al. (2020), *All you need to know about model predictive control
  for buildings*, https://doi.org/10.1016/j.arcontrol.2020.09.001.
- Chen et al. (2026), §4, https://arxiv.org/html/2611.33946v1. Mức 28% trong
  bài dùng phép chấm lại với trọng số comfort 0.006, khác trọng số 0.6 của
  cuộc thi; không dùng con số này làm mục tiêu gain dự kiến của nhóm.
- [Source R14 M28 đã khóa](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/bc8f06a02a9e0ecdd63a17f8ebccc4a61b589d71/team/research/nmindui_20261209).

### R16: giảm điện bơm bằng cách tăng nhiệt độ nước

R16 bổ sung cho R15 một phép chọn nhiệt độ nước. Khi nước nóng hơn, cùng một
lượng nhiệt cấp cho coil có thể cần ít lưu lượng và áp suất bơm hơn. Ngược lại,
bình nước mất thêm nhiệt ra ngoài. Nhóm thử tối thiểu hóa tổng điện bơm quy đổi
và tổn thất nhiệt của bình, trong khoảng nhiệt độ cho phép. Mô hình này chưa
xét đầy đủ năng lượng làm nóng bình và nhu cầu ở các bước sau.

Đối chứng đã hoàn thành ở Fairbanks và Denver, mỗi bên đủ 8640 bước. Fairbanks
giảm loss khoảng 0.0441%; chi phí giảm nhưng carbon tăng. Denver tăng loss
khoảng 0.0440%, dù phần phạt comfort giảm. Do Denver vượt ngưỡng tăng loss đã
đặt trước, nhóm dừng R16 để dành thời gian cho hướng khác. Không tính mean năm
ca từ hai ca này. Bốn lượt hoàn tất đã được kiểm nguồn, reward và artifact;
CSV reward của đối chứng R15 khớp từng byte với lần chạy R15 trước đó.
[Bằng chứng R16](../research/nmindui_20261209/R16_RESULTS.json).

### R17: chọn tỷ lệ điện/gas theo giờ

Từ khác biệt của hàm mục tiêu ở trên, R17 thử thay hệ số 1.9 bằng tỷ lệ giữa
chi phí biên của điện và gas sau khi cộng hai thành phần cost và carbon.
Chỉ sử dụng giờ và thứ quan sát được; giá gas lấy trung bình năm vì chưa biết
tháng. Ngày lễ giữa tuần vẫn là một giới hạn. Giữ nguyên mô hình dự báo, band
comfort và grid để tách tác động của thay đổi này. Công thức và tích hợp đã
qua kiểm tra phần mềm và review độc lập. Ở cặp Fairbanks đủ 8640 bước mỗi
arm, bản sửa M32 tăng loss khoảng 0.0094% và tăng phần phạt comfort 3.085%.
Phần phạt cost/carbon giảm nhưng không bù được comfort. Cả hai ngưỡng loss
và comfort đều trượt nên nhóm dừng sớm, không chọn R17 và không tính mean
năm ca. Công thức chi phí đúng với các priors đã khai báo vẫn chưa đủ để cải
thiện điều khiển khi mô hình và comfort penalty còn xấp xỉ.
[Bằng chứng R17](../research/nmindui_20261209/R17_RESULTS.json).

### R12: bổ sung tỷ lệ hồi lưu liên tục

Nhóm bổ sung các tỷ lệ pha gió tại đó nhiệt độ gió trộn vừa bằng mức đặt
gió cấp. Cách này tận dụng phương trình pha trộn thay vì tăng đều số mốc.
Đối chứng đủ8640bước mỗi bên tại ba ca: Fairbanks không đổi; Denver và Phoenix
tăng loss lần lượt8.9163e-7 và8.2533e-7. Các điểm mới thực sự được chọn, nhưng
chưa đem lại lợi ích về tổng loss. Nhóm dừng thử nghiệm, giữ R04 và không nộp
R12. Atlanta bị ngắt, Singapore chưa chạy, nên không tính mean năm ca.
[Bằng chứng R12](../research/nmindui_20261209/R12_RESULTS.json).

### R19: dự báo khối nhiệt để tính ramp sưởi

Nhóm thử dùng mô hình không khí và khối nhiệt đang học để tính lượng nhiệt
không đổi cần cấp trước ca làm, rồi lấy bước đầu làm mục tiêu điều khiển.
Trên cặp Fairbanks đủ8640bước mỗi bên, phần phạt comfort giảm41.82% nhưng
tổng loss tăng1.2873%. Phần tăng cost/carbon lớn hơn comfort tiết kiệm được.
Nhóm dừng R19, không tính mean năm ca và không nộp competition. Kết quả cho
thấy bám mục tiêu nhiệt tốt hơn chưa đồng nghĩa tối ưu hàm chấm.
[Bằng chứng R19](../research/nmindui_20261209/R19_RESULTS.json).

### R20: nới biên mục tiêu khi phòng đã ổn định

R20 tham khảo cơ chế earned margin của [CtrlX](https://github.com/MorS1337/sb26-stop-heating/blob/main/policies/ctrl_x.py).
Nhóm áp dụng trên R04, thêm điều kiện cả nhiệt độ đo và ước lượng đều trong
dải comfort. Khi đạt điều kiện, mức nới tăng 0,0004 K mỗi bước, tối đa 0,04 K.
Khi có vi phạm, phòng đó dùng lại mục tiêu R04 ngay. Phần nới đã tích lũy được
xóa lúc khởi động hoặc nghỉ đêm; các phòng đã chuyển setback giữ nguyên.

Đối chứng năm cặp, mỗi policy 8640 bước, cho mean loss R04 là 0,0113170808172
và R20 là 0,0112864716191, giảm 0,2705%. Cả năm ca đều giảm loss: Fairbanks
0,0741%, Denver 2,0172%, Phoenix 1,1291%, Atlanta 0,3887%, Singapore 0,3503%.
Tuy nhiên phần phạt comfort Fairbanks tăng 5,63e-6, vượt ngưỡng 1e-6 đã đặt.
Vì vậy nhóm chưa chọn R20 thay R04, dù đã đưa bản thử đi chấm Kaggle. Tại
lần kiểm cuối, Kaggle vẫn đang chạy và chưa có điểm R20.
[Bằng chứng R20](../research/nmindui_20261209/R20_RESULTS.json) đã được audit
đủ 10 lượt. Source và notebook nằm ở [nhánh R20](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/codex/r20-earned-margin).
Nhánh hiện tại chỉ đồng bộ bằng chứng; chưa ghép R20 với các bản preheat.

### R19 và R21: kiểm tra mục tiêu làm ấm từ mô hình

R19 tính mục tiêu làm ấm từ trạng thái không khí và khối nhiệt, thay cho ramp
R04. Trong cặp Fairbanks, phạt comfort giảm 41,82% nhưng loss tổng tăng 1,2873%
vì phần chi phí và carbon tăng nhiều hơn. Nhóm dừng R19 và không nộp Kaggle.
R21 chỉ giữ các đề xuất hạ mục tiêu so với R04 để kiểm riêng nhánh này.

Ở cặp Fairbanks, R21 chỉ hạ mục tiêu 37 lượt phòng trong 29 lần quyết định
preheat. Loss giảm 8,84e-10, tương đương 0,0000021%; mức thay đổi quá nhỏ để
ưu tiên lần nộp tiếp theo. Nhóm dừng sàng lọc R21 sau cặp đầu. Đây là quyết
định phân bổ thời gian, chưa chứng minh R21 không có ích ở khí hậu khác.
[R19](../research/nmindui_20261209/R19_RESULTS.json) và
[R21](../research/nmindui_20261209/R21_RESULTS.json) giữ nguyên kết quả riêng;
không có mean năm ca của hai bản này. Code, kiểm chứng và bản nháp có Codex
hỗ trợ; nhóm cần tự đọc và giải thích lại trước khi dùng trong báo cáo cuối.

## 6. Thảo luận và giới hạn

Phép trim R04 có bằng chứng đáp ứng protocol đã đặt. Một số bản tiếp theo
giảm mean loss nhưng vẫn làm một vài ca xấu hơn, nên nhóm giữ R04 làm mốc.
R16 cho thấy một thay đổi có thể giảm chi phí mà tăng carbon; cần đọc từng
thành phần thay vì chỉ nhìn một tổng số. Kết quả âm được giữ để giải thích
vì sao không chọn phương pháp đó. Chưa đủ bằng chứng để tuyên bố tối ưu
đầy đủ, cải thiện leaderboard hay tổng quát hóa sang building chưa thấy.

Chưa có holdout/multiple-seed evaluation, phân tích robustness rộng hoặc human release signoff. R13/R15 đã chấm 0,00952; R20 còn chờ điểm. Không lấy mục tiêu loss trong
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
