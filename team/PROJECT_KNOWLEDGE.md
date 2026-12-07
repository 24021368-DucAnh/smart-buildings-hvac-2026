# Nguồn mã và kết quả kiểm chứng

## Trạng thái tích hợp B/C — 03/12/2026

Base chung vẫn là `pid_water`; source A dùng cho MVP/SoftHeat của C là `67e550c`.
Hai lượt submission đã được người dùng báo là đã gửi; Public Score mới chưa xác minh.
Nhánh B `027567b` bổ sung source và bằng chứng nghiên cứu ComposerV3/HeatTrim;
việc nhận source không tự bật các policy này hoặc thay hai artifact đã nộp.
C1 H1b tiếp tục đóng băng. Các nhận định Stage1 V2 và hợp đồng A trong mục
26/11 là lịch sử; không áp sang A67 hoặc coi là quyết định phát hành hiện tại.

Tài liệu được lập ngày **26/11/2026** và bổ sung theo các mốc bên dưới. Mỗi mốc giữ kết quả và giới hạn tại thời điểm đó. Các số liệu đi kèm trạng thái kiểm chứng và giới hạn sử dụng.

Thông tin mới của lần tiếp nhận nằm ở `HANDOFF_AUDIT_20261126.json`,
`STAGE1_RESULTS_20261126.md/json`, `B05_PLAN.md` và
`submission/STATUS_20261126.json`. Các kết quả cũ bên dưới
giữ scope/SHA lịch sử, không tự chuyển sang policy mới hoặc ghi lại receipt.

Benchmark Stage1 đã đủ 5 DEV-SMALL: mean `0.044957105767529905`, giảm 16.97%
so A cũ, 48.74% so PID-water. A cũ thắng lại ở Atlanta và Singapore; Stage1
thắng 3/5 ca. Mean bốn ca ngoài Fairbanks kém A cũ 2.39% (sensitivity hậu nghiệm).
Comfort contribution trung bình giảm, energy cost/carbon contribution tăng so
A cũ. Không kết luận mọi chỉ tiêu đều tốt hơn hoặc transfer đã giải quyết.

Ba full mới mất 1895.702s evaluator wall, 0.501285 CPU core-hours; driver
1897.272s dưới budget2400s. Hai full reuse giữ source/hash/SHA cũ, không tính là
compute mới. Một attempt Denver bị turn interruption, không summary/CPU cuối,
giữ sidecar và registry INTERRUPTED. Full suite234 tests+34subtests đạt;
fresh clone không generated53 tests đạt. Technical AI review chỉ là kỹ thuật.

## 1. Nguồn ưu tiên và phiên bản

1. Quy định cuộc thi/giảng viên đã xác nhận; các điểm chưa xác nhận giữ UNVERIFIED.
2. Mã nguồn được pin và log thực chạy.
3. FINAL v2.1: 00_START_HERE, 01_MASTER_PLAN, 02_COMMON_CONTRACT,
   04_MEMBER_B, 06_TEMPLATES; các PDF do thành viên cung cấp, không vendoring vào Git.
4. Ý tưởng và tài liệu tham khảo cần được kiểm chứng với các nguồn trên.

| Nguồn | Phiên bản/bằng chứng | Cách dùng |
|---|---|---|
| [Official starter kit](https://github.com/smart-buildings-2026/starter-kit) | `1fb75606d12e016463fbc63de704967c5b2bf9d5`; Apache-2.0, LICENSE/NOTICE giữ nguyên | Simulator, reward, evaluator, baselines, scenario generators và metadata APIs |
| [Nhóm](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026) | nền kiểm chứng `3dd6b3a850354ea1eddfe58b9c8d2926f48bff31` | Bao gồm wrapper/policy zone A; Git author commit này là `Gnudxxx` |
| `pid_water` | `smart_buildings/baselines/pid_plus.py`, thuộc official revision trên | Nền kỹ thuật provisional/fallback; không tự coi là Base thắng mọi scenario |
| A / `member_a` | `team/policy/member_a_policy.py`, `zone_controller.py`, `team/evaluate_a.py`, tại `3dd6b3a` | Kế thừa `PIDWaterResetPolicy`, thay zone logic. B dùng để đánh giá, không nhận là code B viết |
| [Ridge, scikit-learn 1.6.1](https://scikit-learn.org/1.6/modules/generated/sklearn.linear_model.Ridge.html) | objective chuẩn `||y-Xw||² + alpha||w||²`; dependency pin trong pyproject/uv.lock | Tài liệu thuật toán và implementation độc lập dùng làm đối chứng unit test |
| [NumPy 2.0 solve](https://numpy.org/doc/2.0/reference/generated/numpy.linalg.solve.html) | runtime pin NumPy 2.0.2 | Giải hệ tuyến tính cho Ridge; không tự nhận phát minh thuật toán |

Hai notebook công khai trong Master Plan (`jazivxt/smart-buildings-facilities-v17`,
`malyshevdanil/smart-buildings-probe-zone-pi-k10`) hiện **NOT VERIFIED** về source,
license/version và reproduction của nhóm. Chưa sao chép code/weights của chúng;
không nhận Public score tác giả công bố làm điểm của nhóm.

B01–B04 ban đầu được làm khi code B còn dirty/untracked: Git SHA trong receipt
là HEAD nền tại thời điểm chạy, không có nghĩa toàn bộ code B đã nằm trong commit
đó. B02/B03 giữ patch/archive/fingerprint; B04 giữ SHA256 `forecast.py` và model.
Khi đưa code B lên Git, giữ nguyên SHA lịch sử và dẫn thêm commit/PR bàn giao;
không thay mọi receipt cũ bằng SHA merge mới hoặc tự nhận code đã commit từ trước.

### Đối chiếu baseline của cuộc thi — 27/11/2026

Đọc [Evaluation trên Kaggle](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview/evaluation) và đối chiếu [starter kit Apache-2.0 đã ghim](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5). Tính lại `abs(return / 8640)` cho từng policy trên cùng 30 ca train trong [baseline_returns.json](https://github.com/smart-buildings-2026/starter-kit/blob/1fb75606d12e016463fbc63de704967c5b2bf9d5/baseline_returns.json). Loss thấp hơn tốt hơn.

| Baseline trong scorer | Mean loss | Worst loss | Số ca đứng đầu |
| --- | ---: | ---: | ---: |
| `bang_bang` | 0,22520 | 0,30776 | 0/30 |
| `fixed_setpoint` | 0,06592 | 0,19971 | 12/30 |
| `pid` | 0,06736 | 0,18580 | 0/30 |
| `pid_water` | 0,05414 | 0,21168 | 18/30 |

`all_off` là đối chứng tắt HVAC trong evaluator. `transfer` là mã khung.
`pid_worst`, `pid_econ` và `pid_prop` có trong mã nguồn ngoài bộ bốn policy
được scorer công bố điểm. `pid_water` đã kế thừa economizer và van reheat tỷ
lệ nhưng mặc định `USE_WORST_ZONE = False`.

Kiểm offline bằng 10 mẫu VAV từ [trace Phoenix](B05_PHOENIX_ROOM43_TRACE.md)
lúc 07:20. Với log lượt thử, `pid_water._ahu_error` trả 0 K vì trung bình
296,98376 K còn trong dải 294–297 K. Trên cùng mẫu, `pid_worst._ahu_error`
trả −2,61423 K từ VAV_43. Kết quả so tín hiệu đầu vào. Điểm vòng kín của
`pid_worst` chưa được đo trong phép kiểm này.

Giữ `pid_water` làm đối chứng gốc và A Stage1 `e2c9ae5` làm ứng viên.
Hướng thử tiếp là giới hạn mức can thiệp của tín hiệu phòng lệch kéo dài,
giữ điều khiển theo phòng của Stage1. B05/B06 OFF, holdout đóng. Đóng góp
của B trong đợt này là đối chiếu mã và tính lại điểm từ dữ liệu công bố,
với Codex hỗ trợ. Không có lượt mô phỏng hoặc giờ công mới được xác nhận.

### Thử tín hiệu phòng lệch trên A Stage1 — 27/11/2026

Biến thể giữ A Stage1 `e2c9ae5` và bổ sung tín hiệu vào vòng PID của AHU.
Trong giờ tiện nghi theo lịch, cùng một phòng phải lệch trên 1,5 K theo
cùng hướng qua hai bước liên tiếp. Tín hiệu tăng 0,25 K mỗi 1 K vượt ngưỡng,
tối đa 0,40 K. Giữ tín hiệu gốc nếu trung bình đã yêu cầu mạnh hơn, có
nhu cầu đối nghịch hoặc thiếu kênh điều khiển tương ứng. Mức 0,40 K giới hạn
đầu vào PID. Lệnh quạt, bơm và nước nóng vẫn do PID-water tính.

| DEV-SMALL, mỗi ca 8.640 bước | Stage1 V2 | Tín hiệu phòng lệch | Lượt can thiệp theo AHU và bước |
| --- | ---: | ---: | ---: |
| Fairbanks | 0,09816342 | 0,09807750 | 841 |
| Denver | 0,03992696 | 0,03193605 | 4.601 |
| Phoenix | 0,02850137 | 0,02366401 | 2.043 |
| Atlanta | 0,03122664 | 0,03122903 | 13 |
| Singapore | 0,02696714 | 0,02588079 | 2 |
| **Trung bình** | **0,04495711** | **0,04215748** | |

Thắng 4/5, mean loss giảm 6,23% và worst loss giảm. Regret chuẩn hóa
gộp giảm 10,25%, chi phí năng lượng tăng 0,04%, carbon tăng 1,12%.
Tái dựng 8.639 bước có log nhiệt độ kế tiếp ở Phoenix. Phòng 43 giảm
9,297 đơn vị regret do nóng, nhiều nhất trong các phòng ở ca đó.

Lượt full ban đầu mất 744,132 s wall và 2.625,297 s CPU evaluator cộng
gộp. Bản sửa sau rà soát giữ tín hiệu gốc và xóa yêu cầu đang chờ nếu một
cảm biến vùng của AHU báo NaN/Inf. Regression check và smoke 288 bước đã
qua. Full rerun của bản sửa và các cặp generated-dev đã bị ngắt nên chưa
có điểm. Receipt, source và log nằm ở
`artifacts/stage1-worst-zone-20261127-01/` và `-02/`.

Notebook nộp thử `Team3_A_Stage1_e2c9ae5_WorstZone_Trial.ipynb` có SHA-256
`147c5f029f8ea1d9d1dda98c234ec93ce106c6e3f75094d1460156a23a599142`.
Adapter notebook khớp từng giá trị và kiểu dữ liệu với cả hai phiên bản
tín hiệu trên 17.280 quan sát lưu ở Phoenix và generated-dev `building_0500/atlanta_4`.
Phoenix có 3.007 can thiệp trong replay. Log generated-dev replay không kích hoạt
tín hiệu; phép thử giả lập hai quan sát trên bố cục đó tạo một can thiệp và vẫn
khớp lệnh. Kết quả này xác minh khả năng đóng gói và gọi policy với bố cục
khác. Điểm vòng kín generated-dev và điểm Kaggle còn thiếu. Bản thử nằm trong
`-02/trial-submission/`, kèm receipt đo wall và CPU riêng.

Đóng góp của B là thiết kế tín hiệu, đối chiếu V2, kiểm truy vết theo phòng
và đóng gói thử với Codex hỗ trợ. Mã PID-water kế thừa starter kit
Apache-2.0, điều khiển VAV kế thừa A. Giờ công người chưa có xác nhận.
B05/B06 OFF, holdout đóng.

### Bàn giao Gemini và đối chứng generated-dev — 29/11/2026

Đã kiểm cả tám hash tệp trong ZIP Gemini. Báo cáo ghi ComposerV3 giảm loss
26,4% và thắng 6/6 ca screening 456 bước. Lượt đó dùng lớp tương thích Python
và RNG khác. ComposerV3 ghép cả sửa VAV, Worst Zone và plant continuous, nên
con số không đo riêng hiệu ứng của notebook Worst Zone. Báo cáo B01 đưa ra
cơ chế hợp lý trong simulator cho đuôi nhiệt độ lớn. Cấu hình Atlanta trên
máy gốc khớp 1,2 kg/m³ và 1.005 J/(kg·K). Riêng việc đóng B01 cần kiểm
thêm căn pha log và mức độ đại diện trước khi cập nhật trạng thái.

Driver trong ZIP dùng các biến thể ComposerV3 cho cả đối chứng và ứng viên.
Nó cũng có thể thoát vòng lặp sớm nhưng vẫn chia loss cho số bước yêu cầu.
Lượt đối chứng generated-dev dùng trực tiếp các cell policy từ hai notebook
đã băm, adapter server giả lập local và evaluator chính thức. Thư mục bằng
chứng là `artifacts/generated-stage1-notebook-20261129-01/`. Tiêu chí đặt
trước là loss giảm và regret tăng tối đa 5%. B05/B06 OFF, holdout đóng.

**Kết quả đủ 8.640 bước mỗi policy.** Ở `building_0500/atlanta_4`,
V2 và Worst Zone cùng loss `0.03451446919284833`, regret chuẩn hóa
`248.24220262723964`, cost `605.273789999376` và carbon `141.02467154428905`.
Ghép timestamp và occupancy thành công. Hash CSV reward, AHU và nhiệt độ
khớp từng byte giữa hai lượt. Kết luận `KEEP_V2`. Giữ Worst Zone làm ứng
viên nghiên cứu; ca này chưa chứng minh lý do dùng lượt submit tiếp theo.
Wall của cặp là 1.955,145 giây và CPU evaluator cộng gộp là 3.819,141 giây.
SHA-256 `decision.json` là
`384e2a64b77f24453c380d5a5015cd1afbdab94558e40191d527b1394fcac3e9`.

### Đối chứng local ComposerV3 với Stage1 V2 — 29/11/2026

Giữ nguyên ZIP và mã ComposerV3, kiểm hash nguồn
`bf2ba2d14ac70dd6295f53c2fa6f6cd018fafbcde038508e6fea98ca8cf1057d`.
Driver sửa ở `artifacts/b07-composer-v3-20261129-01/run_standard_b07.py`.
Mỗi policy chạy evaluator chính thức trong tiến trình và môi trường riêng.
Đối chứng nạp các cell controller của notebook Stage1 V2 ghim `e2c9ae5`.
Composer thử đủ các tầng A/B/C đã khai báo trong gói, với B05/B06 OFF.
Driver kiểm số bước, input hashes, giá trị action, thành phần reward,
timestamp và occupancy ghép cặp. Codex hỗ trợ driver và kiểm chứng cho B.
Thay đổi plant continuous thuộc đề xuất phối hợp với C.

8/8 test từ ZIP đạt trên máy gốc. Pilot 1.152 bước × hai ca giảm mean loss
2,91%. Fairbanks V2 → Composer loss 0,07113859 → 0,06873348 và regret
61,19454 → 61,52360. Phoenix loss 0,01559879 → 0,01547555 và regret
25,19546 → 24,92469. Tiêu chí đặt trước yêu cầu mean loss giảm và mỗi
ca không tăng quá 10% về loss hoặc regret. Pilot đạt và chuyển sang
suite DEV-SMALL 5 ca × 8.640 bước. Holdout đóng, V2 là bản chính.

**Full DEV-SMALL đã xác minh**, 10 episode × 8.640 bước. Score V2 tái hiện
đúng từng ca so với bảng Stage1 đã lưu.

| Ca | Loss V2 | Loss ComposerV3 | Regret V2 | Regret ComposerV3 |
| --- | ---: | ---: | ---: | ---: |
| Fairbanks | 0,09816342 | 0,09389757 | 603,94 | 592,16 |
| Denver | 0,03992696 | 0,03826536 | 515,46 | 492,78 |
| Phoenix | 0,02850137 | 0,02726832 | 388,69 | 371,05 |
| Atlanta | 0,03122664 | 0,02223802 | 297,27 | 207,86 |
| Singapore | 0,02696714 | 0,02523311 | 231,87 | 214,56 |
| **Mean loss / tổng regret** | **0,04495711** | **0,04138048** | **2.037,23** | **1.878,41** |

Composer thắng 5/5, mean loss giảm 7,96%, regret gộp giảm 7,80%. Cost và
carbon chuẩn hóa gộp giảm lần lượt 10,86% và 5,86%; riêng carbon Phoenix
tăng nhẹ. Full wall 1.273,207 giây, CPU evaluator 5.721,688 giây cộng gộp.
Receipt và CSV tại `artifacts/b07-composer-v3-20261129-01/full/`.
SHA-256 `decision.json`
`d43fefde6eeea7f513b2f8fb410dce4bd93407e59665dc66d8ff0e840986dbd4`.
Giữ V2 làm bản chính. ComposerV3 đủ cơ sở để kiểm tiếp trên generated-dev
và phối hợp với C về phần plant. Chưa có điểm generated-dev hay Kaggle
của ComposerV3, không suy kết quả pilot Gemini thành điểm full trên máy gốc.

### ComposerV3 trên generated-dev Atlanta — 29/11/2026

Đã chạy mới cả hai policy trên `building_0500/atlanta_4`, cùng weather,
layout, timeline và occupancy, đủ 8.640 bước mỗi policy. V2 nạp đúng notebook
`e2c9ae5` và CSV reward tái hiện đúng hash của lần đối chứng trước.
ComposerV3 giữ hash mã pilot/full DEV-SMALL. Loss V2 → Composer là
`0.03451446919284833 → 0.03450974737585273` (−0,01368%), regret chuẩn hóa
`248.24220262723975 → 248.20287573314272` (−0,01584%). Ca mới gần hòa.
Wall cặp 1.994,281 giây, CPU evaluator cộng gộp 3.901,297 giây.

Cặp đạt tiêu chí chạy thử đã đặt trước. Đề xuất một lượt Kaggle thử cho
ComposerV3 dựa vào 5/5 ca DEV-SMALL và kết quả gần hòa trên ca generated-dev
này, sau khi nhóm xác nhận phần plant và kiểm notebook đóng gói. Giữ V2 là
bản chính. B05/B06 OFF, holdout đóng. Chưa submit Kaggle. Receipt
`artifacts/generated-composer-v3-20261129-01/decision.json`, SHA-256
`207a5b841cf19107209ff64e445cd0febfb5d3c6eee04c1554d23383335cd28e`.

Hồ sơ kỹ thuật [B05/B06 OFF](B05_WORKLOG.md) đã chốt ở phạm vi Member B.
Gói `Team3_ComposerV3_C_Review.zip` chứa notebook, mã ComposerV3 gốc,
receipt và các điểm cần C rà. Notebook khớp từng byte của lệnh discrete
và continuous trên 17.280 quan sát B03 (Fairbanks và Phoenix). Replay
từng ca mất 14,312 / 16,927 giây wall và 13,906 / 16,359 giây CPU.
Notebook SHA-256
`b5affabda09f84726920ebeead68f49dad66a5cdf5570730f8daff698ad8d644`.
Nguồn và receipt local ở `artifacts/composer-v3-c-review-20261129-01/`.
Đóng gói và replay do Codex hỗ trợ cho B. C review và G2 đang chờ.
V2 vẫn là bản chính, holdout đóng, server Kaggle chưa chạy và chưa submit.

Ngày 30/11 bổ sung rà plant local vào `Team3_ComposerV3_C_Review_v2.zip`.
Replay 17.280 quan sát B03 xác minh phạm vi kênh lệnh, công thức trần áp
suất và điều kiện tắt/bật lại bơm. Phoenix có 1.239 bước lệnh bơm bị chặn
và 122 bước mở lại ngay sau khi chặn. SAT guard không kích hoạt trong hai
log; kiểm riêng bốn tình huống tổng hợp đạt. Log benchmark ghép theo thời
điểm sau khi chuẩn hóa định dạng timestamp. Bằng chứng và checklist cho C
nằm trong `artifacts/composer-v3-c-review-20261129-01/`. Đây là rà local
do Codex hỗ trợ cho B. C review và G2 vẫn chờ, chưa submit Kaggle.

Rà vật lý local bổ sung ngày 30/11 nằm trong `Team3_ComposerV3_C_Review_v3.zip`
và `artifacts/composer-v3-c-physical-20261130-01/`. Probe cùng trạng thái
cho thấy giới hạn áp suất Fairbanks giảm lưu lượng ba VAV 30,72% và giảm
nhiệt phòng 1,17–1,24 K sau 5 phút; chênh còn 0,17–0,22 K sau 15 phút.
Phoenix bật lại bơm có áp đặt dương nhưng nước chưa chảy tại mốc tự nhiên
đã chọn. Probe có reheat cưỡng bức cho lưu lượng ngay trong bước bật.
SAT guard cưỡng bức làm nhóm phòng ấm hơn 0,016–0,621 K sau 5 phút.
Các probe bổ sung bằng chứng cơ chế cục bộ, giữ V2 làm bản chính và
ComposerV3 ở trạng thái thử nghiệm. B05/B06 OFF, holdout đóng, chưa submit.

### Git, Kaggle và đối chứng generated-dev lạnh — 01/12/2026

Đối chiếu các head và PR ref trên origin. Main vẫn `e5363a0`. Head mới
`f043f06` trên `feature/a-zone` của Benn326 chưa vào main. Thêm cờ A,
copy action, ánh xạ tín hiệu AHU/nước nóng và vùng nhớ nhiệt trước để chuẩn
bị ML. Log A ghi điểm local 0,03826 trên 26/30 ca Stage1, chưa phải một
điểm full hoặc điểm Kaggle. Kiểm replay hai ca B03, 17.280 mẫu: bật A cho
lệnh khớp Stage1 V2, tắt A cho lệnh khớp PID-water. Public leaderboard ghi
`INT3405E2_Sotsoatchamcom` 0,04832 với bốn lượt. Tab Submissions yêu cầu
quyền đăng nhập để đối chiếu từng version.

Chạy cặp notebook V2/ComposerV3 đã băm trên `building_0501/fairbanks_3`,
8.640 bước mỗi bản. Phân tích thời gian dưới dải sưởi theo phòng từ cùng
log, dùng phase quan sát đã kiểm ở B05. Toàn bộ bằng chứng thư mục
`artifacts/generated-composer-fairbanks-20261201-01/`.

**Kết quả full**. Hai notebook đủ 8.640 bước, timestamp và occupancy khớp.
V2 → Composer loss 0,12479655 → 0,12116730 (−2,91%), regret chuẩn hóa
1.578,06610 → 1.532,76362 (−2,87%). Cặp mất 1.485,189 giây wall, cộng
2.879,844 giây CPU evaluator. Đối chiếu nhiệt độ và occupancy từng phòng
tái dựng chính xác regret ở 8.639 bước có mẫu kế tiếp cho 104 phòng.
Tổng giờ-phòng dưới dải 27.607,92 → 27.755,42; trong giờ có người
6.086,92 → 6.127,33 (+40,42 giờ-phòng), độ-giờ thiếu nhiệt khi có người
21.675,81 → 21.216,21 K·giờ-phòng (−2,12%). Room 104 AHU 11 tăng đoạn
lạnh liên tục có người từ 200 lên 480 phút dù độ-giờ phòng này giảm.
Giữ V2 làm bản chính, hoãn nộp thử ComposerV3 để cô lập trần áp suất
nhánh sưởi; benchmark cả gói chưa quy nguyên nhân bất lợi riêng cho trần
áp suất. B05/B06 OFF, holdout đóng. Codex hỗ trợ đối chứng và audit cho B.

#### B07 — Truy vết room 104 / AHU 11 trong đoạn 8 giờ

Ca `building_0501/fairbanks_3`, 29/03/2023 **06:10–14:10 theo giờ mô phỏng**,
96 bước có người, ngưỡng sưởi 294 K. Hai lượt dùng cùng timeline và occupancy.
Ánh xạ `room_104 → VAV_104 → ahu_11`, cột `zone_6_temp` và hậu tố AHU
`_10`. Căn lệnh và lưu lượng theo mốc kết thúc bước, dùng mẫu nhiệt độ của
dòng kế tiếp để lấy trạng thái cuối bước. Tái dựng chính xác regret ở 8.639
bước dùng được, giữ riêng mẫu cuối thiếu nhiệt độ kế tiếp.

| Trong cùng khung 06:10–14:10 | V2 | ComposerV3 |
| --- | ---: | ---: |
| Nhiệt độ trung bình room 104 (K) | 293,110 | 293,424 |
| Nhiệt độ thấp nhất (K) | 290,213 | 290,776 |
| Nhiệt độ tại mẫu cuối (K) | 292,722 | 293,995 |
| Tổng thời gian dưới 294 K (phút) | 340 | 480 |
| Độ-giờ thiếu nhiệt của phòng (K·giờ) | 8,007 | 4,611 |
| AHU 11 ON (phút) | 480 | 480 |
| Cạnh bật/tắt trong đoạn | 0 / 0 | 0 / 0 |
| Lưu lượng AHU trung bình (m³/s) | 3,483 | 2,860 |
| Tổng gió AHU (m³) | 100.301 | 82.372 |

Trong 30 phút trước đoạn, AHU 11 chạy 25 phút ở V2 và 20 phút ở Composer.
V2 có đoạn ON 05:40–05:55, Composer ON 05:45–05:55. Cả hai ON liên tục từ
06:00 đến hết cửa sổ. Tại 06:10 room 104 ở 290,427 K (V2) và 289,622 K
(Composer), nên hai lượt đã khác trạng thái lúc vào cửa sổ.

**Kết luận B07.** Đợt 8 giờ dưới dải không đi cùng thời gian AHU 11 tắt.
Composer cấp ít gió hơn khoảng 17,9% và duy trì room 104 sát dưới ngưỡng,
trong khi V2 nhiều lần vượt ngưỡng rồi tụt sâu hơn. Vì vậy thời lượng lạnh
tăng nhưng thiếu nhiệt tích lũy giảm. Log gió cấp tổng gần nhau về nhiệt độ
trung bình (284,585 / 284,525 K), song log không có đủ áp suất, lưu lượng
riêng VAV và nhiệt reheat để quy nguyên nhân cho cap áp suất. Giữ V2 và
khuyến nghị đối chứng cô lập cap nhánh sưởi ở bước kế tiếp. Không chạy lại
mô phỏng. B05/B06 OFF, holdout đóng.

B dùng Codex hỗ trợ căn mốc, ghép log và kiểm bằng chứng. CSV cửa sổ và
receipt hash có tên `room104_ahu11_window.csv` và `room104_ahu11_trace.json`
trong thư mục đối chứng generated-dev lạnh.

#### B07 — Bỏ trần áp suất nhánh sưởi của ComposerV3

Ca `building_0501/fairbanks_3`, 8.640 bước. Đối chứng dùng lượt ComposerV3
gốc đã ghim. Bản ablation bỏ đúng phép gán trần áp suất khi SAT command
chuẩn hóa dương; các nhánh còn lại giữ nguyên. Kiểm 17.280 quan sát trên
hai ca B03 cho thấy chỉ các slot áp suất AHU trong nhánh sưởi đổi trên
cùng đầu vào. Ghép timestamp và occupancy toàn ca, tái dựng chính xác
regret cho 8.639 bước có mẫu nhiệt độ kế tiếp. Báo cáo từng phòng dùng
ngưỡng theo lịch của simulator.

| Chỉ số | ComposerV3 gốc | Bỏ trần nhánh sưởi |
| --- | ---: | ---: |
| Loss toàn ca | 0,12116730 | 0,12106586 |
| Regret chuẩn hóa toàn ca | 1.532,764 | 1.520,600 |
| Chi phí / carbon chuẩn hóa | 229,205 / 406,932 | 247,322 / 420,922 |
| Room 104 dưới dải khi có người, toàn ca | 6.505 phút | 6.025 phút |
| Đợt liên tục dài nhất room 104 | 480 phút | 195 phút |
| Room 104 độ-giờ thiếu nhiệt khi có người | 57,328 | 80,025 |
| Room 104 dưới ngưỡng trong cửa sổ cũ 8 giờ | 480 phút | 345 phút |
| Room 104 độ-giờ thiếu nhiệt trong cửa sổ cũ | 4,611 | 7,474 |
| AHU 11 ON trong cửa sổ cũ | 480 phút | 480 phút |
| AHU 11 lưu lượng trung bình cửa sổ cũ | 2,860 m³/s | 3,471 m³/s |

Bỏ cap làm các đoạn dưới ngưỡng ngắn hơn nhưng thiếu nhiệt của room 104
tích lũy sâu hơn. Loss toàn ca gần hòa (−0,084%) và regret giảm 0,794%,
đổi lại cost và carbon tăng. **Không đưa biến thể bỏ trần vào notebook
nộp.** V2 vẫn là bản chính, B05/B06 OFF, holdout đóng. Không lấy kết quả
một ca để suy hiệu ứng trên tòa khác. Lượt mới 1.771,233 giây wall và
1.633,547 giây CPU evaluator. B dùng Codex hỗ trợ ablation và audit.
Receipt trong `artifacts/generated-composer-heat-cap-ablation-20261201-01/`.

B07 đã chốt ở phạm vi kỹ thuật của Member B. Giữ ComposerV3 gốc làm ứng
viên thử nghiệm, giữ V2 chính và loại biến thể bỏ trần nhánh sưởi. Hồ sơ
[B08](B08_HANDOFF.md) ghim Git, notebook, hai input generated-dev và
biên bản tái lập. Clone sạch đã nhập Git bundle, đạt 45 test + 20 subtest
và smoke ComposerV3 288 bước với input trong gói. G1/G2/G3 vẫn chờ xác
nhận nhóm. B05/B06 OFF, holdout đóng, chưa submit.

## 2. Nguồn code và trách nhiệm

Base điều khiển dùng các policy quy tắc/PID từ starter kit. Mô hình B04 là Ridge dự báo ΔT từ dữ liệu transition; đây là thuật toán có sẵn được triển khai và kiểm chứng cho bài toán. Policy chạy offline.

A phụ trách điều khiển van phòng; B phụ trách dữ liệu, đặc trưng, mô hình dự báo và đánh giá; C phụ trách plant, tích hợp và đóng gói. Hiệu quả của module điều khiển cần được chứng minh bằng ablation. Kiểm tra kỹ thuật và xác nhận nghiệm thu của nhóm là hai bước riêng.

| File/phần | Nguồn và mức kế thừa | Kiểm chứng |
|---|---|---|
| `smart_buildings/`, `score_leaderboard.py`, dependencies, LICENSE/NOTICE | Official starter kit | Giữ nguyên; B đọc/dùng APIs, không viết lại evaluator/reward |
| `team/policy/*`, `team/evaluate_a.py`, MEMBER_A_LOG | Code A từ Git `3dd6b3a` | B audit và benchmark. |
| `team_tools/audit_data.py` | B mới, gọi loader/metadata chính thức, đối chiếu sensor/proto/normalizer | unit tests + runtime audit hai building |
| `benchmark.py`, `run_batch.py`, `score_generated.py` | B mới bao quanh official evaluator/summary; công thức từ FINAL v2.1 | tests âm membership/steps/NaN/duplicate, smoke/full thật |
| `dataset.py`, `collect_transitions.py` | B mới, dùng official env/policy/metadata, lưu NPZ và provenance | synthetic contract tests + corpus thật; không lấy latent state làm feature |
| `forecast.py` | B mới triển khai Ridge chuẩn bằng NumPy, persistence và causal features | đối chiếu sklearn trong test, train-only, model reload/reproduction |
| `forecast_diagnostics.py` | B mới tái dùng validator/causal features/frozen model B04; không fit/simulator | residual/slices/coverage/past-lag/readback và artifact binding tests; nguồn phase là simulator/vav/environment official |
| `prepare_scenarios.py` | B adapter đường dẫn từ whitelist B03 | giữ source, chỉ đổi đường dẫn và metrics destination, tests + generated smoke |
| `audit_main.py`, `compare_bases.py`, `assemble_benchmark.py` | B mới, gọi lại evaluator/wrapper A/receipt | audit ownership, bounded jobs, strict assembler và provenance tests |
| `tests/*`, notebook B, manifests, registry, ghi chú B | B mới theo FINAL v2.1 và source APIs | số thật lấy từ output; fixtures synthetic không phải score mô phỏng |
| C / submission | Chưa có bằng chứng đủ trong repo tại lần đọc 26/11 | Chờ hồ sơ nguồn, thời gian và receipt Kaggle của C |

## 3. Kiến trúc và hợp đồng dữ liệu

`Official env + metadata -> B01 audit -> B02 runner/summary -> B03 transitions ->
validator -> B04 per-zone causal features -> train-only Ridge -> MAE/RMSE`.

- Observation/action thay kích thước theo building; dùng field names/metadata.
- Zone temperature được giải chuẩn hóa về Kelvin. Heating/cooling setpoint sensor
  là raw Kelvin trong source đã kiểm tra. `-0.2 * 5 + 295 = 294 K ≈ 20.85°C`.
- Command được chọn khác measured actuator state. Sensor VAV có phase delay;
  target B04 là delta giữa hai observation liên tiếp, không phải latent temperature.
- Corpus: observations `(T+1,D)`, action/reward/target `T`; label `T[t+1]-T[t]`.
  Chỉ features hiện tại/quá khứ; rewards/future state/hidden IDs không vào infer.
- Train buildings 1/2/4; validation 5/7; generated 0500 evaluation-only. Không fit
  scaler/hệ số trên generated-dev; frozen holdout chưa mở.
- B04 có 16 features/zone, Ridge alpha=1 cố định, persistence delta=0; model offline.
  Validation MAE giảm nhưng generated-dev MAE tăng. **B05 chưa bật.**
- B01 dictionary 807 dòng đại diện hai building; không phải toàn bộ khả năng vật
  lý đã được chứng minh. Giữ delta tail lớn để điều tra, không âm thầm clipping.

## 4. Thời gian và trạng thái bằng chứng

| Giai đoạn | Thời điểm bằng chứng | Nguồn thời gian/status |
|---|---|---|
| B01/B02 audit/harness | 20–21/11/2026 | Small checks + registry; log run có wall/CPU khi đo được |
| B03 collector/corpus | 22–23/11/2026 | dataset.json/episode.json, hashes, lineage, registry datasets |
| B04 + main compatibility | 25/11/2026 | B04_checks, model hash, metrics, tests và notebook-cell log |
| Hai case Base × ba policy | 25–26/11/2026 | 6 full runs; A/Phoenix bổ sung 468.160 s wall, 0.124722 CPU-core-hours |
| Hoàn thiện DEV-SMALL / delivery | 26/11/2026 | Đủ 15/15 full cases, strict assembly exit 0; xem DEV_SMALL_RESULTS/B_DELIVERY_CHECKS |

UTC/ISO timestamps trong registry là thời gian thực của công cụ; diễn giải ngày
cho nhóm theo Asia/Saigon. Wall-clock là thời gian chờ hoàn tất, CPU-core-hours
lấy từ process CPU khi đo được. Timeout/interruption không có CPU đầy đủ thì
để trống/null. **Person-hours của B/A/C chưa có worklog xác nhận, không suy đoán.**
Không cộng CPU-hours với giờ lao động cá nhân; không suy giờ làm từ số commit.

Run bị ngắt/timeout được giữ nguyên, không đổi thành thành công. Public exports
chỉ chuẩn hóa/redact đường dẫn máy; số, timestamps, trạng thái và hash gốc giữ
nguyên. Raw receipts/logs/NPZ/model lớn ở `artifacts/` hoặc `data/generated/`,
không có trong Git. URI trong public registry là logical relative reference;
không có nghĩa artifact đã được upload hoặc teammate đã tải được.

## 5. Scoring, provenance và nghiệm thu

`loss_s = abs(total_reward_s / 8640)`, `mean_loss = sum(loss_s)/N`, mỗi scenario
trọng số bằng nhau. Thấp hơn tốt hơn. Smoke 288 không phải score. Hai-case mean
không phải DEV-SMALL; DEV-SMALL không phải Kaggle score.

Assembler xác minh exact membership, policy, 8640 steps, finite reward, duplicate
JSON/scenario, SHA/config/runtime environment, canonical official assets, và source
archive không sửa numerical code. Nó không tạo receipt producer giả cho run cũ.
Hash summary của legacy run chỉ là hash quan sát khi assembly; run mới có producer
summary binding và before/after pin cho code + actual scenario/weather inputs.
Before/after pin không được gọi là giám sát liên tục mọi bước.

Dataset reuse mới phải so numerical pin của producer leaf gốc qua lineage với
current inputs. Với legacy, cần supplemental audit thật đã bind archive/episode;
thiếu thì từ chối reuse mới, không tự bịa audit. Đọc/validate corpus lịch sử vẫn
giữ nguyên mức bằng chứng lịch sử, không âm thầm sửa JSON/NPZ cũ.

## 6. Quyết định và các phần chưa hoàn tất

- G0/Kaggle Safe — cập nhật ảnh người dùng ngày 26/11/2026: `Team3 Safe PID-water 20261126 - Version 2` hiện `Succeeded`, điểm hiển thị `0.07414`; mô tả lượt nộp ghi official pid_water và B05 OFF.
  Còn thiếu URL, submission ID, đối chiếu hash artifact và xác nhận G0 của C. Điểm `0.41179` thuộc TransferPolicy. Ảnh người dùng mới ghi `Team3 Checkpoint A Stage1 e2c9ae5 - Version 2` ở trạng thái `Succeeded`, Public Score `0.04832`. SHA-256 ảnh `230cadad4df9de8541662b7b9f7f10d9f7c100309e4823b3bd7819a1932b6c80`. Điểm theo ảnh ngày 26/11/2026. URL, submission ID, hash đối chiếu notebook trên tài khoản và xác nhận nhóm còn thiếu.
- Base kỹ thuật dùng chung để so sánh đã chốt là official `pid_water` tại `6fb101e`, constructor mặc định, evaluator stock và DEV-SMALL 5 ca × 8.640 bước. Cấu hình và SHA-256 đã ghim trong `configs/base_technical.yaml`. G1 vẫn PREPARED_FOR_HUMAN_REVIEW và chờ xác nhận A/C.
- A Stage1 `e2c9ae5` V2 là ứng viên nộp có Public Score tốt nhất trong ảnh đã lưu. Dev-SMALL mean 0,04495711 so với 0,08769696 của PID-water, thắng 4/5 ca. Kết quả Stage1 dùng để đối chiếu, đồng thời giữ PID-water làm mốc chung cho các module và fallback.
- A cần no-input-mutation và enabled/disabled identity trước composition. B chỉ
  ghi nhận phát hiện, không tự sửa policy A hoặc nhận phần đó là B đã hoàn thành.
- C sở hữu submission/composer/plant optimization. Không nhắn/submit thay khi
  chưa được giao. Người dùng đã cho phép merge phần B đạt kiểm chứng ngày 26/11; điều
  này không phải Kaggle authorization hoặc G1 approval.
- DEV-FULL 30, full generated-dev 20, frozen holdout, B05/control gain và online
  B06 chưa chạy. Tối ưu theo evidence và paired ablation, không bảo đảm top điểm.
- Suite ngày 26/11 đã VERIFIED_FULL_SUITE_ASSEMBLY trong `DEV_SMALL_RESULTS.json`.
  A có mean thấp nhất nhưng còn regression Denver/Phoenix; không chọn theo mean
  đơn lẻ hoặc hardcode policy theo building/weather ID.

Quyết định 27/11: thử parent A `56d2329` trên prefix 1.152 bước Atlanta cho loss cao hơn Stage1 V2 0,54%, dừng ở pilot. Đã kiểm notebook V2 offline với 1.152 quan sát và giữ lượt Kaggle 0,04832. Xem `team/submission/CHECKPOINTS.md` để biết bằng chứng và điều kiện nộp tiếp.

## 7. Cách tiếp tục và cập nhật tri thức

Đọc README, file này, kế hoạch B và small checks. Xác minh Git status/HEAD trước
thay đổi. Mỗi task cập nhật source/revision/trách nhiệm, lệnh và exit code thực, output
status, wall/CPU scope, hạn chế và next step. Khi merge, kiểm tra staged files
không chứa machine paths/data/binaries; chạy test ở clone không có generated data.
Kết quả kiểm tra kỹ thuật chưa thay xác nhận nghiệm thu của nhóm. Giữ Safe và snapshot trước.

Notebook B và MAIN_B04_REVIEW là ghi chú để hiểu/tái hiện, không phải báo cáo học
phần do sinh viên tự viết. Mỗi thành viên phải tự giải thích feature, split, loss,
nguồn code, đóng góp mới và kết quả thất bại khi vấn đáp.

## 8. Tiến độ B01–B09 theo FINAL v2.1

Nguồn lịch: `04_MEMBER_B.pdf`, mục task-by-task; không đổi deadline vì làm sớm.

| Task / lịch kế hoạch | Trạng thái kiểm chứng và việc tiếp theo |
|---|---|
| B01 / 19–20/11 | Audit/mapping/units/chronology usable; 807 dòng đại diện hai building. Chưa xác minh vật lý mọi sensor và delta tail; không ghi hoàn tất tuyệt đối. |
| B02 / 20–22/11 | Runner/scorer/manifest/registry usable; smoke, full và DEV-SMALL 15 cases thật; generated-dev full20 chưa chạy; holdout prepared_not_frozen, chưa đánh giá. |
| B03 / 22–26/11 | Corpus thật 6 episodes đã validate lại: 51,840 transitions. Policy thu là official pid_water provisional, không relabel thành Base cuối. |
| B04 / 27–29/11 | Đã làm sớm fixed Ridge/persistence offline; MAE/RMSE per-building/zone, plots/model hash trong B04_checks và artifacts. Validation tốt hơn, generated MAE xấu hơn; cần residual/sensor-phase/action-diversity audit trước control. |
| B05 / 29/11–02/12 | FIXED và RULE đều trượt bộ tiêu chí DEV-SMALL. Giữ B05 OFF. Đã kiểm chứng BASE/FIXED/RULE đủ 5 ca, mỗi ca 8.640 bước. Ridge 30 phút trượt offline ở Atlanta/Singapore. Hai mốc sưởi khả thi khi có áp nước; pilot xung sưởi trượt ở Fairbanks. [Nhật ký B05](B05_WORKLOG.md). B06 OFF, holdout đóng, chờ G1/G2. |
| B06 / 01–04/12 | OPTIONAL, NOT IMPLEMENTED. Chỉ thử bounded online calibration từ transition đã quan sát, reset state theo episode và ablation; tắt nếu yếu/chậm. |
| B07 / 03–05/12 | Chưa nghiệm thu control gain/G2. So cùng Base/suite/source, paired delta, mean/worst/win-loss, comfort/energy/carbon và runtime; không suy gain từ MAE. |
| B08 / 06–08/12 | Chưa thực hiện G3/holdout. Reproduce ledger và candidate composer trước; holdout chỉ mở một lần khi nhóm quyết định, không dùng tune. |
| B09 / 09–11/12 | Notebook/source/time notes hỗ trợ học và vấn đáp; sinh viên tự viết báo cáo và giải thích. Chưa có báo cáo học phần tự viết hoặc nghiệm thu vấn đáp. |

Ưu tiên tiếp: A sửa copy/flag contract; C bổ sung Safe/G0 và composition evidence;
B phân tích residual validation và action coverage với dữ liệu sẵn có trước khi
đề xuất thêm compute. Không mở B05/B06 chỉ vì B02 đã có điểm.

## Bằng chứng bàn giao — 26/11/2026

Latest suite: `DEV_SMALL_RESULTS.json`; code/test/time evidence: `B_DELIVERY_CHECKS.json`.
Suite status: VERIFIED_FULL_SUITE_ASSEMBLY. 179 passed, 15 warnings, 34 subtests passed in 87.10 s (0:01:27). G1 remains NOT APPROVED. Git delivery references belong to actual commit/PR history; do not fabricate future SHA.

## Chuẩn bị nộp thử theo yêu cầu người dùng — 26/11/2026

B01–B04 đã merge PR4, main `ed0791728fbfbccd07bf03c6509fb7f3c7306562`.
Người dùng tiếp tục yêu cầu gói đầy đủ và hướng dẫn tự nộp. Đã chuẩn bị builder
`team_tools/build_kaggle_trial.py` và `KAGGLE_TRIAL_GUIDE.md` để hỗ trợ C; không
upload, tự đồng ý Rules, submit hoặc ký G0/G1 thay nhóm.

Nguồn handshake thật: Ayush Rai, TransferPolicy Notebook v1 (Apache-2.0),
https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook; Data page yêu cầu
subclass server.Policy và chạy server.run, khác CLI evaluate.py local.
Notebook gói embed official PID/PID-plus và candidate A với đúng hash mã nguồn,
chỉ bỏ imports tới các class đã định nghĩa trước; wrapper do B tích hợp
kiểm tra action mà không clip/đổi điều khiển. Không đưa Ridge vào policy.
Kaggle data/server không vendoring; license input Kaggle riêng với code Apache.

Replay actual exported cells trên288 observation liên tiếp ×2 building ×2policy
khớp BIT_EXACT với code gốc. Đây là replay từ corpus có sẵn, không simulator run
hoặc control score; base class server được stub local. Bootstrap/server/Kaggle
hidden runtime, notebook saved version và Accepted/score vẫn NOT RUN.
Guide nêu rõ UI editor/Submit chưa xem trong tài khoản người dùng; không đoán tên file
output hoặc quota. C tiếp tục owner submission; các phần đóng gói, kiểm thử và hướng dẫn không thay đổi thuật toán PID hoặc chứng minh thứ hạng.

## B04 frozen-model diagnosis — 26/11/2026

Task tiếp theo được người dùng giao khi Safe đang scoring: `B04_DIAGNOSTICS.md/json`
và CLI `team_tools.forecast_diagnostics.py`. Không đổi model/features/normalizer,
không collect/fit/holdout hay can thiệp notebook đang nộp. Reproduce đủ 12metric
building×model cũ trong 1e-10; input/source hashes kiểm tra trước/sau, no dropped rows.
Giữ ba run diagnostic raw riêng; tổng processCPU40.546875 s, không phải giờ lao động cá nhân.
Person-hours chưa ghi nhận; tests/previous training/Kaggle không cộng vào số này.

Generated0500 Ridge MAE kém111/120 zone; vùng abs(delta)<=0.1 K gồm 634,143 mẫu:
persistenceMAE0.011013 vs Ridge0.132188 K. Ridge tốt hơn với delta>1 K, giải thích
tradeoff RMSE/MAE về mặt số học. Đây là retrospective label slices, không được
dùng delta tương lai để chọn model/fallback lúc inference. Generated đã xem là
development evidence, không còn là final held-out acceptance cho nghiên cứu mới.

Coverage generated có 114/120 reheat channel hằng. Pearson lag chỉ mô tả closed-loop
observations, không causal effect. Reheat readback[t+1] khớp command[t]100%; damper
khớp max(command_native,0.1)100% **trong tolerance 1e-5**, không bit-exact/thermal
response. Default floor lấy từ official VAV source, không fit từ generated data.
Large sensor jumps còn tồn tại; B01 physical plausibility chưa đóng. Quyết định
giữ Ridge offline/B05off, validation-led next design; chưa thử model/control mới.

Người dùng screenshot trong chat26/11 cho thấy team có TransferPolicy trước đó Succeeded,
PublicScore0.41179; bản SafePID-water Version 2 vẫn Notebook Running ở thời điểm
ảnh. Đây là USER_PROVIDED_UI_EVIDENCE, chưa có URL/version-code/runtime độc lập
để lưu ledger đầy đủ. Không gán0.41179 cho SafePID-water/A hoặc tự ký G0/G1;
nhận định cũ “chưa thấy bằng chứng submission nào” đã được bổ sung bằng ảnh này.

## Member C — foundation ngày 30/11/2026

Nhóm đã xác nhận dùng PID-water làm Base theo thông tin Member C cung cấp. `configs/base_lock.yaml` lưu nguồn, hash và bằng chứng liên quan. C bổ sung Composer/Validator cùng `tests/test_contract.py` và `tests/test_composition.py`. Base tham chiếu là `e5363a0`, code C mới đang là thay đổi local và được nhận diện bằng hash trong log kiểm chứng.

42 test mới đạt, 240 test đã chạy đạt cùng 34 subtest. Test fixture có Git add/commit được dành cho người dùng. Smoke thật 288 bước với flags tắt khớp action PID-water từng byte và reset khớp Base mới. Chưa có đánh giá cải thiện control score cho Composer. A cần bàn giao interface/reset, B/C cần chốt mức đặt khi khởi động và đăng ký group policy vào runner. C04 cung cấp mapping áp suất đã kiểm chứng trước khi C ghi các slot đó.

## Member C — hardening Task 4 ngày 01/12/2026

C bổ sung kiểm thử trước khi sửa Composer/Validator: metadata bắt buộc và nhất quán, alias bộ nhớ đầu vào/đầu ra, context do Composer tạo, Base gọi đúng một lần mỗi bước và reset qua nhiều episode. Comment/docstring mới dùng tiếng Việt không dấu. Phần này kế thừa PID-water chính thức tại Base `e5363a0`; không thay thuật toán A/B hoặc simulator/reward/evaluator.

VERIFIED: 81 test foundation; regression đã chạy đạt 279 test và 34 subtest, 14 cảnh báo dependency, pytest 91,60 giây và tiến trình wall 93,294 giây. Test Git staging được giữ cho người dùng, không chạy lại tự động. Replay PID-water thật trên observation tổng hợp gồm hai episode × 32 bước, hai kích thước K/V và hai cách sắp mapping khớp từng byte khi flags tắt; không phải control score. Smoke 288 bước ngày 30/11 là evidence của phiên bản trước; smoke/full với code hardening hiện tại NOT RUN. CPU và giờ lao động cá nhân của lượt này chưa đo.

Nền ghép đã qua kiểm thử local, còn chờ người phụ trách kiểm tra và bàn giao module thật: A cần copy action, reset, action_slots và factory/config tương thích; B review đăng ký composed trong evaluator process con, giữ tương thích phần thay chuỗi bootstrap của compare_bases; A/B/C chốt mức đặt khi B bật máy sau C. Phương án wrapper mới chỉ là đề xuất, chưa sửa runner. Mapping áp suất còn thuộc C04; C mặc định không được ghi nhóm áp suất thô. Chi tiết API và đề xuất nằm trong README. Raw logs và fingerprint nguồn giữ local; chưa chuyển sang Task 5/C05, chưa commit/push hoặc nộp Kaggle.

## Member C — C04 Plant Audit ngày 01/12/2026

Người dùng đã review/chấp nhận Task 4 foundation theo 81 targeted, 279 regression/34 subtests và synthetic parity; yêu cầu không mở rộng Composer/test khi chưa có vấn đề cụ thể. C04 được duyệt đầy đủ năm bước, chỉ audit source/dữ liệu và tạo tài liệu. Source hiện tại `101033c46aeb72a358b24c7f59071daea2604068`; giữ nguyên Base lock/source IDs lịch sử. [C04_PLANT_AUDIT.md](C04_PLANT_AUDIT.md) lưu công thức, nguồn và Knowledge Transfer.

VERIFIED FROM SOURCE: năm action groups có cùng native ranges trên 30 config public train; pressure binding được đối chiếu exact device/field tuples, thêm dictionary runtime lịch sử train1/train8. Các slot minh họa không phải constants inference. Metadata hiện không có ordered action-name map, pressure_indices còn gom unknown: unseen binding chưa chứng minh thì không tự cấp quyền. AHU chỉ cooling; SAT sensor trả setpoint, r cap 0,7 và p floor200 Pa trong config hiện tại; water pressure dùng bar, flow Kv chia3600. Coil có effectiveness/discharge saturation, boiler tank có quán tính. Base mặc định USE_SENSOR_BAND=False và USE_WORST_ZONE=False; không suy hành vi từ tên lớp/docstring. HWS heating_request_count không phải effective heat demand. Boiler energy-balance không gate OFF nên HWS OFF không tự chứng minh gas0.

VERIFIED FROM EXPERIMENT — lịch sử, kiểm số học hôm nay: đủ 15 DEV-SMALL exports; Base mean 0,08769696, Comfort/Energy/Carbon share45,33%/23,75%/30,92%. Fairbanks Base loss 0,30178389, E+C69,05%; A giảm Fairbanks chủ yếu E+C, không comfort. Denver/Phoenix A tiết kiệm chi phí nhưng comfort xấu hơn và tổng loss tăng. Ba CSV Base Fairbanks8640 dòng/file finite/aligned, reward sum khớp; chưa có pressure/water/valve trace hoặc producer receipts để quy nguyên nhân. Empty-step E+C chiếm30,10% loss Fairbanks không đồng nghĩa tránh được toàn bộ. Shipped reference0,21167865 khác numerical simulator lịch sử, không dùng làm paired control baseline mới.

HYPOTHESIS: H1 AHU pressure trim-and-respond3,80/5, H2 SAT–recirc3,60/5, H3 water pressure 3,25/5 theo weights user35/25/20/15/5. Điểm là lựa chọn nghiên cứu, không simulation result. Chưa chọn/triển khai C05, fit model hoặc dùng simulator internals làm inference features. Ưu tiên H1 có điều kiện mapping/handoff; paired test phải đủ 5×8640 mỗi phía và xét comfort/worst-case, sau đó same-A/B integration ablation. Smoke288 trên Composer hiện tại mới là đề xuất có budget/acceptance, cần người dùng duyệt riêng.

UNKNOWN/handoff: tỷ trọng fan/AC/pump/gas, saturation frequency, cold-vs-hot occupied-zone causes và gain từng H; cần B bàn giao raw receipts/source/config/trajectory và review runner registration, A bàn giao interface/reset/copy. C trước B nên không biết final ON intent; tránh dựa Base discrete để bỏ chuẩn bị startup setpoints. Không đổi order/ctx/runner trong C04. Chờ người dùng review C04, chọn hướng rồi mới lập C05 trước G2 ngày 05/12. Không chạy simulator, holdout, test suite mới hoặc thao tác ghi Git hoặc Kaggle trong audit.

## Member C — C05 H1b implementation ngày 02/12/2026

Người dùng chấp nhận C04/chọn H1b và cho phép implementation/tests, vẫn yêu cầu review trước simulation. [C05_H1B_IMPLEMENTATION.md](C05_H1B_IMPLEMENTATION.md) là handoff. Source nền101033c; code C1 mới local, source/test hashes lưu riêng. Module, kiểm thử và tài liệu thuộc phần C; thuật toán T&R và PID-water là các phương pháp kế thừa.

`AdaptiveStaticPressureController` trong module_c dùng local named action records + action_spec hợp lệ để resolve từng AHU pressure, loại HWS/unknown; không nhận raw index/verified flag để cấp quyền. Binding scope LOCAL_ONLY; metadata Kaggle thiếu ordered map thì empty action_slots/no-op và xóa state, deployment UNKNOWN. Dictionary runtime lịch sử train1/train8 được đối chiếu bằng test, không có metadata runtime hoặc simulator mới. Semantic resolver kiểm consistency, caller còn phải lưu provenance records public API.

Bốn defaults 0.25 K/0.025/0.15/M3 giữ nguyên. Heating/mixed/reheat chưa quiet thì RECOVER về0; cooling đủ authority/cap mới RESPOND; low demand TRIM; HOLD giữ residual quanh Base mới. Dwell theo consecutive condition, interval theo call M/2M riêng. Warmup/ON feedback, OFF/reset/jump/invalid hard fallback có reason. Rate limit chỉ correction; back-calculate state theo float32 emitted request, không nhận đó là physical response. B off vẫn chạy C; B on chưa handoff thì no-op, không sửa discrete.

VERIFIED FROM EXPERIMENT — synthetic tests only:45 test C1; targeted 126passed0.40 s; regression 324+34 subtests,14 warnings,pytest 84.33s/process wall 85.375 s,exit 0. Test fixture Git staging vẫn dành người dùng, không chạy lại. Independent review tìm lỗi normalizer một AHU làm mất binding khác;2 test đỏ tái hiện rồi sửa per-AHU, patch review đã xác nhận. Metadata MappingProxy được snapshot ở C1; Composer/Validator/A/B/runner/official giữ nguyên. Code/test comments/docstrings Việt không dấu.

Diagnostics mặc định không ghi log; bật counters/snapshot để phân biệt actual modified timesteps và AHU-steps, mode counts/fallback reasons/pressure/floor/cap proxy. Activation0 không chứng minh gain. HYPOTHESIS giảm loss chưa có simulation evidence; C06/Optuna/CMA-ES/holdout chưa chạy. Next gate: người dùng kiểm tra phần mã thay đổi, quyết định local-only smoke và B review registry/config/binding provenance; Kaggle mapping còn UNKNOWN. Không thao tác ghi Git hoặc Kaggle hoặc gửi tin B qua công cụ.

## Deadline Mode — 02/12/2026

Ưu tiên hai candidate mới, không đổi tên/no-op để đủ số lượng. [DEBT_REGISTER.md](DEBT_REGISTER.md) là sổ nợ ngắn; source/receipt thô giữ local. Bản evaluate Data Kaggle khớp byte local; core relay dùng protobuf map cho dict, nên không dựa vào normalizer key order để suy named pressure binding. Kiểm tra schema/protobuf là tổng hợp, chưa phải actual relay/simulator. C1 deployment hiện BLOCKED theo đường binding đang có; C1/Composer/Validator/Base/A/B/runner giữ nguyên trong milestone này.

Builder bỏ prose ngày/commit/G1 ghi cứng; 7 focused packaging tests đạt, code cells/metadata trước-sau giống nhau. A remote pin `67e550c46e9208883f4d2ccb65b4d8cfda134b0e` có thay đổi preconditioning/OFF và được đề xuất dự phòng, chưa sự chấp thuận của người phụ trách hoặc benchmark mới. UI checkpoint A Stage1 e2c9ae5 V2 Succeeded/0.04832 không chứng minh bản A mới. Simulator budget/fallback selection còn chờ người dùng; mọi thao tác ghi Git hoặc Kaggle vẫn do người dùng.

## A67 fallback — owner permission và smoke ngày 02/12/2026

Người dùng duyệt fallback A67 và xác nhận A cho phép đúng revision 67e550c. Hai file A được chép nguyên/kiểm blob hash, Base closure khớp revision A; không Git merge hoặc chỉnh thuật toán. C1 đóng băng trong sprint, không nghiên cứu mapping hoặc mở rộng Composer. Actual checkpoint V2 ID 374336850 khớp class AST e2c9ae5; score0.04832 không gán A67.88 kiểm thử trọng tâm và192step synthetic replay đạt; smoke A/Base288 đạt 30.559s/21.422 s. Full paired10jobs trên năm DEV-SMALL đang chạy, hard budget4 giờ đã được duyệt. Tái sử dụng run_batch/đường đăng ký team.evaluate_a sẵn có, không sửa shared runner; registry thô redirect vào artifacts local, owner B là label của template runner còn C thực hiện batch. Raw source/config/receipts/code snapshots giữ local.

## A67 full paired — 02/12/2026

VERIFIED:10 full jobs,5DEV-SMALL×8640 mỗi policy; source/config/input pins và timestamp/occupancy theo cặp khớp. Base mean 0.0876969553; A67 mean 0.0445004765; giảm 49.26%, loss giảm 5/5. Mean contribution Comfort/Energy/Carbon giảm 28.82/63.62/68.18%; Denver Comfort tăng 5.36% dù tổng loss giảm 2.16%. Batch wall 3397.87 s; không suy giờ lao động. Candidate A67-MVP-20261202 giữ notebook hash 41736eba77cec829d9b3d5ac163ef8588f636e5f286c45e07135e1972200b9f8; local ready, Kaggle status/score mới chưa được người dùng bàn giao. Raw receipts/source snapshots/configs/license/rollback giữ trong gói local. A67-SoftHeat là đề xuất chưa thực thi, chờ owner/config và thêm 5jobs trong hard budget4 giờ. C1 đóng băng, không có simulator gain của C1; C phụ trách audit/integration/evaluation/packaging, không nhận thuật toán A là đóng góp C.

## A67-SoftHeat và receipt Submission 1 — cập nhật cuối Candidate 2 ngày 02/12/2026

Người dùng xác nhận A cho phép đúng source 67e550c và hai override0.35→0 damper/1→2 K reheat; A on/B-C off. VERIFIED: smoke 288 +5 full×8640, local means Base/MVP/SoftHeat=0.0876969553/0.0445004765/0.0529243220; thay đổi +18.93% so với MVP.90 kiểm thử trọng tâm đạt, source/config/input/environment/time-occupancy và CSV components khớp. Giữ MVP làm ứng viên ưu tiên. SoftHeat đạt kiểm tra kỹ thuật nhưng loss trung bình kém hơn; người dùng đã chọn tự nộp SoftHeat để nghiên cứu. Đây không phải quyết định chọn Final hoặc công nhận cải tiến.

Notebook SHA256 `992767c0305cb9914914e52b0b58d82d5342d12714a16af7e54fd08890ddec82`; config SHA256 `c8a0a2f1c226d8a172fc6a198e3fc931f8d1a655a0a580d936aa597a373bd431`. Source A/Base unchanged; benchmark trực tiếp class nhúng notebook, full gateway NOT RUN. Submission 1 USER_REPORTED: Team3 MVP 20261202 V3 notebook Successful/competition Scoring, V2 Cancelled, score UNKNOWN; receipt immutable và hash 0aeeceae… đã lưu, không sửa receipt cũ. C1 frozen; không thao tác ghi Git hoặc Kaggle. Project Recovery snapshot giữ local, thuật toán A và đóng góp C được tách rõ.

## Checkpoint latest-A đã đối chiếu remote — 26/11/2026

Audit remote mới phát hiện3commit trên `feature/a-zone` chưa có trong main6fb101e:
72c1daf(two-stage damper/one-call wrapper),56d2329(zone PI),e2c9ae5(preconditioning
và log5climates). Git authorBenn326; không suy AI usage hoặc giờ làm ngoài log A.
Những đánh giá3dd6b3a trước đó vẫn đúng với source cũ, không tự gán sang A mới.

Hai stale chore branches có lịch sử riêng không chung merge-base với main hiện
tại; chỉ là setup/layout cũ, không merge chúng để “cập nhật toàn bộ”. Không thấy
C implementation trong các heads/PR công khai của repo; không kết luận C chưa
làm gì ngoài Git. Previous C/TransferPolicy UI score0.41179 chưa source-pinned.

Builder `build_kaggle_trial --policy-ref <full40SHA>` lấy A từ immutable Git blobs,
PID/PID-plus từ HEAD được ghi nhận, đóng gói notebook tự chứa. `checkpoint_engine`
dùng cùng source cho evaluator độc lập. Không sửa/merge numerical files của A
chỉ để nộp thử; checkpoint là composite source được ghi rõ, không gọi là toàn bộ
main tự động chạy trên Kaggle. Official code source content đối chiếu1fb7560
không đổi. B05/Ridge/online/C plant không được tự thêm vào action.

Log mới của A có mean0.05044 trên5weathers cùng building1 (chưa raw receipts).
DEV-SMALL của B là5building khác nhau; không so trực tiếp mean0.05044 với0.05414
để nhận “best”. Bộ kiểm chứng trước checkpoint dùng replay,288smoke và2full
diagnostic cold/hot; kết quả/recommendation ở `submission/checkpoints/`.

Fresh-instance isolation được kiểm tra, không phải reset() trên instance cũ.
Latest A inherited reset() chưa clear zone integrals, vẫn mutate input action,
chưa có shared enable/disable identity. Các vấn đề này còn trước G1/composition;
standalone snapshot không thay chữ ký A/C. Nộp thử checkpoint vẫn chưa có điểm
Kaggle cho đến khi platform chấm xong; tác nhân không upload/submit trong bước này.

## Tiếp nhận có chọn lọc nghiên cứu từ phiên AI khác — 26/11/2026

Nguồn local commit `a530376bc453dcbd17f8cd4be2720f8b9e448b14` của cùng repo:
copy `prestart_readiness.py`, 5 tests và receipt; sửa riêng kế hoạch để khớp
đề án user cung cấp. Không cherry-pick toàn clone hoặc thay tri thức hiện tại.
Code được phiên Codex khác hỗ trợ, hiện được đọc source/hash và chạy lại độc lập.
Không suy AI usage của A/C hoặc person-hours.

Readiness tái hiện đúng 110 cửa sổ/660 bước, 3400 AHU-step OFF đi cùng hai lệnh
continuous tại min. Dữ liệu thuộc PID-water B03; chưa chứng minh capability/gain
của B05, càng không đại diện cho hành vi A Stage1. Audit cohort dùng onset tương
lai làm nhãn; replay lịch dùng current/past flags. Không đưa cohort mask tương
lai vào inference. Lịch 60-phút-ahead là observation hợp lệ từ lịch, khác future
temperature. Xem receipt cho scope cố định đúng năm episode.

Weather ablation +1 feature tái hiện đúng số liệu: MAE tăng cả Atlanta/Singapore
dù RMSE giảm, nên dừng biến thể. Model/corpus cũ giữ hash. B04 baseline 5 phút
không tự thành model 30 phút. Truy vết 8113 zone transitions >5 K trên hai tòa
validation và 12 sự kiện chọn trước chỉ hỗ trợ phase alignment/correlation;
chưa tách causal contributions hoặc nguyên nhân biên độ. B01 vẫn chưa đóng.

PID-water tại `6fb101e` là Base đối chứng/fallback kỹ thuật; A Stage1 `e2c9ae5`
là candidate. Đây chưa là human G1 của A/C. Phương án B05: kiểm tổ hợp lệnh,
FIXED 30 phút, RULE, rồi forecast nếu đủ căn cứ; B05/B06 vẫn OFF.

Ảnh mới user cung cấp ghi cả Safe PID-water V2 và A Stage1 V2 Notebook Running.
Không truy cập live account và chưa có notebook URL/submission ID để đối chiếu
bytes với local artifact. Không gán score TransferPolicy 0.41179 cho hai bản này.

## Kết thúc vòng xung nhiệt và bàn giao HeatTrim — 02/12/2026

[Hồ sơ pilot và notebook](submission/HEAT_TRIM_20261202.md) chốt hai ca ngắn.
Xung nhiệt trượt cả Fairbanks 288 bước và generated-dev lạnh 144 bước.
Dừng sau 63 giây trong ngân sách 600 giây. Dùng HeatTrim đóng băng để bàn
giao bản thử Kaggle theo yêu cầu nhóm. Đã đối chiếu action local, điểm Public
0,015 chưa được xác nhận. Stage1 V2 giữ mốc đã có 0,04832 theo ảnh của nhóm.
B05/B06 OFF và holdout vẫn đóng.


## C07 — Checkpoint evidence ngày 07/12/2026

[Evidence portable](c07_evidence/summary.json) tách diagnostic HeatTrim V1 khỏi các đối chứng Water Reset V2 script 378972220. Tất cả là cửa sổ reset 288 bước. Fairbanks loss so V2 lần lượt grid -0.089656%, Uniform +0.104527%, Persistence +0.058981%, continuous -0.001969%. Phoenix không đổi trong các đối chứng V2. P cải thiện comfort contribution nhưng tổng loss tăng do phần plant. Continuous phát 173 validated AHU pressure commands ngoài grid cũ ở Fairbanks, chưa có bằng chứng gain đủ để ưu tiên promote.

Receipts giữ SCREEN_REJECT theo gate 2% đã khai trước lượt chạy. Người dùng đã bỏ 2% làm gate cứng sau đó. Các kết quả hiện dùng để đọc tradeoff và quyết định validation rộng hơn, chưa là full validation hoặc quyền nộp. Counter solver failure continuous còn UNKNOWN. Raw evidence/package được sao lưu chỉ đọc tại archive local ignored, có hash. Git index của checkpoint giữ nguyên.

Hướng đọc nguồn tiếp là cost/carbon của phần điện và nhiệt sưởi, rồi joint HWS target–AHU/valve. HWS temperature reset theo peak valve đã tồn tại. Nguồn sơ cấp và giới hạn chuyển giao được ghi trong [log C](log_c.md). AI hỗ trợ các công cụ và thí nghiệm theo scope C duyệt, giữ attribution của official baseline và nguồn nhóm.


### C07 — Heat-penalty sensitivity, 07/12/2026

Exact Water Reset V2/lưới 25, chỉ tách estimated heating-lift penalty ở extreme: lambda .06/.12/.24. Six short reset jobs technical VALID trong 153.67 s. Fairbanks low loss +0.677670%; high loss -0.284693%, comfort contribution +3.836296%, cost -1.699838%, carbon -1.158715%; Phoenix không đổi. High đủ tiêu chí cân nhắc validation rộng hơn (paired-loss tolerance 1e-9), chưa promote. Không dùng gate 2%, không full/holdout/Kaggle hoặc tuning thêm. Package/source/receipt hashes và công thức nằm trong [log C](log_c.md) và [evidence hiện có](c07_evidence/summary.json). Archive heat-penalty mới độc lập; lịch sử C07 giữ nguyên. AI hỗ trợ ablation và kiểm chứng theo scope C duyệt, Reviewer PASS trước batch.


### C07 — Constrained allocation trên B, 07/12/2026

Candidate adaptation Chen §4 giữ predictor B và baseline exact Water Reset V2. 10 local short diagnostic jobs VALID trong 235,33 s, không phải Kaggle/full suite; loss delta Fairbanks +6,540%, Denver +5,395%, Phoenix -2,800%, Atlanta -4,973%, Singapore +18,182%. Verdict IMPROVE=phát triển tiếp, chưa promote. Occupancy lần lượt 133/1/156/1/0 steps mỗi arm; không có original-band sample vượt 5 K. Forecast feasibility không đồng nghĩa actual comfort; energy proxy không phải official cost/carbon exact. Source/wiring/receipts và attribution trong [log C](log_c.md) và [summary](c07_evidence/summary.json); archive riêng giữ raw bất biến. Chưa tuning/economics/full/holdout/Kaggle thêm.
