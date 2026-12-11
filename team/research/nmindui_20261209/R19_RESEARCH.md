# R19 — tính mục tiêu sưởi trước ca làm bằng mô hình nhiệt

## Vấn đề và lựa chọn

R04 tăng mục tiêu nhiệt tuyến tính theo khoảng cách tới band và số bước còn
lại. Phép tăng này chưa dùng nhiệt độ khối nhiệt, hệ số đáp ứng của phòng
hoặc tải nhiệt đã học để tính đường đi tới giờ bắt đầu. R13 chỉ nới thời gian
chuẩn bị sau một ngày vắng người. R19 thử thay riêng đường tăng mục tiêu sưởi,
trên R04, để đo tác dụng trước khi cân nhắc ghép với R13/R15.

Ba lựa chọn là giữ ramp hiện tại, tính ramp theo mô hình đang có, hoặc tối ưu
MPC nhiều bước với cả AHU/HWS. Chọn cách thứ hai vì tái dùng mô hình online
hiện tại, không thêm solver hay tham số tuning. Đây là dự báo với công suất
nhiệt không đổi trong một chân trời, không phải nghiệm tối ưu toàn hệ thống.

## Phương pháp

Giữ nguyên công thức quyết định bắt đầu preheat, margin comfort, grid, trọng số, observer,
water loop và logic khi đang trong giờ comfort. Chỉ xét bước ngoài giờ mà
R04 đã chọn engaged. Thời điểm bật thực tế vẫn có thể đổi theo trajectory và lead_scale. Số bước N = max(1, ceil(wait_hours*12 - 3 - 1e-6)); ba
bước dự phòng độ trễ lấy từ ramp hiện tại. Không dùng occupancy tương lai.

Gọi T là nhiệt độ không khí ước lượng, M là nhiệt độ khối nhiệt ước lượng,
g là gain (K/W mỗi bước), k là coupling (W/K), l là tải đã học ngoài giờ (W),
u là công suất nhiệt HVAC không đổi (W). Mô hình dùng trong thử nghiệm:

    T_next = (T + g*(k*M + l + u)) / (1 + g*k)
    M_next = M + beta*(T_next - M)

M khởi đầu dùng cùng phép chiếu mass_now của dispatcher hiện tại. Tính T_free
sau N bước với u=0 và độ nhạy s_N = dT_N/du bằng cùng truy hồi tuyến tính.
Lượng nhiệt cần trong mô hình là u=max(0, (comfort_low-T_free)/s_N). Dùng nhiệt
độ không khí sau bước đầu tiên làm low target, chặn trong band setback tới
comfort_low. Giữ high target từ R04; các phòng đang trên comfort_low giữ low
cũ để không đổi nhánh cooling. Tính lại mỗi bước từ quan sát mới.

Đây là lượng nhiệt yêu cầu, chưa chắc thiết bị cấp được. Dispatcher giữ giới
hạn lưu lượng, coil và nước. Chặn low target ở comfort_low cũng có thể làm
mất khả năng đạt đích dự báo. Không tuyên bố bảo đảm comfort hay tiết kiệm.
Nhiệt độ khối nhiệt và tải đều là ước lượng; mô hình mass ở trên là xấp xỉ
cho chân trời, không đọc trạng thái ẩn của simulator. Nếu model không hợp lệ,
giữ target R04 và ghi số lần bỏ qua. Không sửa source nmindui gốc.

## Phạm vi và kế hoạch thực hiện

- [x] Thêm model_preheat.py: helper truy hồi và subclass R04, flag-off identity,
  reset counters, diagnostics về số bước/zone thay đổi.
- [x] Test đích dự báo bằng phép nhân ma trận độc lập; kiểm khối nhiệt lạnh,
  dữ liệu không hợp lệ, không sửa input, band, giữ cooling/occupied/night-idle,
  reset và action notebook/local giống nhau.
- [x] Nối evaluator/runner theo pattern hiện có và builder notebook M35.
- [ ] Review độc lập source/package, chạy focused tests một lần đủ dùng.
- [ ] Commit source sạch rồi paired R04/R19: một worker/thread, 8640 bước,
  tối đa 4200 giây toàn batch, 1200 giây mỗi arm, roster năm ca đã khóa.
  Nếu một ca vượt loss/comfort gate rõ ràng thì dừng và giữ partial evidence.
- [ ] Chỉ tính mean khi đủ mười arm. Giữ gates cũ: gain >=0.1%, delta loss
  từng ca <=1e-7, delta comfort <=1e-6, activation và provenance hợp lệ.
  Mọi lựa chọn chấm thăm dò Kaggle phải ghi riêng với promotion.

Không mở holdout, không đổi bộ chấm hoặc hardcode thành phố/building. Không
chạy đồng thời hai simulator. Mốc package không tự chứng minh control gain.

## Nguồn và đóng góp

- Phương trình dispatcher/observer kế thừa nmindui V2, Apache-2.0; xem
  PROVENANCE.json. Phép truy hồi và tích hợp mới có Codex hỗ trợ.
- Liên hệ optimum start: EnergyPlus Engineering Reference 24.1,
  System Availability Managers, đã dẫn trong R13_RESEARCH.md:
  https://bigladdersoftware.com/epx/docs/24-1/engineering-reference/system-availability-managers.html
  R19 không sao chép hoặc tái hiện thuật toán ASHRAE của EnergyPlus.
- R12 vừa được sàng lọc tại commit ebe3feb: thêm lựa chọn hợp lý về vật lý
  không đồng nghĩa loss tốt hơn. Vì vậy R19 cần đối chứng riêng.

## Kiểm chứng và đổi định danh

Đổi tên nghiên cứu local từ R18 sang R19 vì nhánh mới của nhóm đã dùng R18
cho occupancy rearm. Không đổi thuật toán do việc đổi tên. Trước đổi tên,
R18 + R04 đạt 38 tests trong 0.51 giây; R18 + builder sau kiểm wiring đạt
18 passed, 1 skipped trong 2.67 giây, 14 cảnh báo dependency. Skip là schema
nbformat tùy chọn chưa có. Kết quả kiểm tên mới sẽ được ghi dưới đây.
Review trước bị gián đoạn khi công cụ hết credit; chưa có verdict PASS.
Simulator, gain, gateway và Kaggle NOT RUN.


## Kiểm chứng source R19 — 11/12/2026

Sau đổi tên: R19 + builder đạt 18 passed, 1 skipped, 14 cảnh báo dependency
trong 3.78 giây. Reviewer độc lập PASS source: oracle ma trận N=1/12/33,
coupling=0 và beta=0, sai khác tối đa 5.69e-14 K; probe hai quyết định xác
nhận hai observer calls, horizon 3 xuống 2, đúng mass_now và tải ngoài giờ,
không guarded step. Ba bước dự phòng là heuristic kế thừa, chưa được đo lại.
u là net HVAC heat, không phải riêng coil power. Package và rollout cần
source committed sạch; chưa có bằng chứng gain điều khiển hoặc Kaggle.


## R19 result — 11/12/2026

Fairbanks completed8640steps per arm at8019809. Audit verified both receipts,
source/input/runtime/diagnostics/reward bindings. Loss increases1.2873257485%;
weighted comfort decreases41.8243152%. Weighted cost delta+0.0002887554049165
and carbon+0.0005554321956340 exceed comfort saved0.0002990559697072.
Model preheat changes556steps, no model skips. Stopped with SIGINT, keeping
partial receipts; no five-case mean or R19 competition submission. M35's public
gateway version had been started while comparison ran; it is not a submission.
REJECT_R19_FAIRBANKS_LOSS_REGRESSION, keep R04. See R19_RESULTS.json. Better
terminal tracking without a fuel objective did not improve total loss here.
