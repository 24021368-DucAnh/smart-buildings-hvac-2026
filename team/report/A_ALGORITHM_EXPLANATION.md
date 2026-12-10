# A — Giải thích thuật toán R01 → R04 → R05

Trạng thái: giải thích từ source, không có benchmark mới. R04 đã có raw audit;
R05 chờ Kaggle. Nhóm cần đọc và diễn đạt lại bằng hiểu biết của mình.

## 1. Bộ điều khiển kế thừa làm gì?

R01 giữ logic nmindui V2, thêm reset xóa last_action. Ở mỗi bước 300 giây,
controller đọc nhiệt độ, cập nhật observer/mô hình online, ước lượng trạng thái
có xét action đang trễ và tạo dải nhiệt mục tiêu theo occupancy. Với từng AHU,
nó xét grid áp suất P, supply-air setpoint S và tỷ lệ hồi lưu r. Mỗi hàng grid
ước lượng nhiệt độ cấp, conductance, reheat coil, chiller và phần lệch dải nhiệt;
chọn hàng có surrogate cost nhỏ nhất, hoặc OFF nếu chi phí OFF không lớn hơn.
Sau đó logic plant kế thừa đặt valve, bơm và nhiệt độ nước; action được encode,
clip rồi chuyển float32. Observer/grid/thermal equations này là phần kế thừa.

Ký hiệu theo source: g_z là air conductance W/K, c_air = AIR_WK = 1.2×1006
W/K trên m³/s, Q = sum(g_z)/c_air là lưu lượng. Surrogate fan power:

`F(P,r,Q) = Q × max(P, P_floor) × (2-r) / eta`, với eta=0.90.

`C = 1.9 × (F + chiller) + sum(coil_z) + 30000 × sum(miss_z)`.

Đây là proxy dùng chọn action, không phải trực tiếp reward chính thức hoặc mô
hình giá/carbon thay đổi theo thời gian. Hệ số 1.9 và 30000 được kế thừa, không
phải nhóm vừa học từ dữ liệu hay tự tối ưu. OFF dùng phần phạt thermal dự đoán.

## 2. R04: hạ pressure, bù damper để giữ modeled flow mọi zone

Với AHU đang ON, mô hình lưu lượng native của zone z là:

`q_z = d_z × qmax_z × sqrt(P / P_design)`, P_design=2000 Pa.

Đặt m=max_z(d_z), P_floor=200 Pa. Khi P>P_floor và m<1, chọn:

`P_new = max(P_floor, P × m²)`

`d_new_z = d_z × sqrt(P / P_new)`.

Vì P_new≥P×m² nên d_new_z≤d_z/m≤1. Thay vào biểu thức q_z cho thấy
`d_new_z × sqrt(P_new) = d_z × sqrt(P)`: cùng trạng thái và cùng max_flow,
modeled flow từng zone giữ nguyên. Source chặn sai số làm tròn tại damper=1.
Nếu pressure không vượt floor hoặc có damper=1 thì không giảm thêm. Ràng buộc
xét mọi zone của AHU, kể cả zone chưa cần comfort; bỏ một zone khỏi max có thể
làm zone đó không giữ được flow. R04 chỉ áp trim sau khi R01 đã chọn plan.

Ví dụ minh họa đại số, **không phải kết quả simulator**: P=800 Pa,
dampers=(0.5,0.25). P_new=200 Pa, dampers_new=(1,0.5). Tích d×sqrt(P)
giữ nguyên ở cả hai zone. Với cùng Q và r, proxy fan power tỷ lệ P nên giảm
75% cho riêng plan này. Không suy ra tiết kiệm điện hoặc loss cả episode 75%.

Giới hạn: đây là bảo toàn flow trong mô hình native tại cùng trạng thái,
trước các giới hạn AHU và encode float32. Không chứng minh nhiệt độ, action,
observer hoặc gas cost hai trajectory giống hệt trong 30 ngày. Modeled fan Wh
là diagnostic trước/sau trim, không phải meter điện đo bởi simulator.

## 3. R05: sửa sự lệch giữa cost lúc chọn và pressure lúc thực thi

Ở R04, grid được xếp hạng bằng pressure ban đầu, rồi chỉ plan thắng mới được
trim. Hai hàng có mức trim khác nhau có thể bị xếp sai thứ tự theo fan cost
sẽ thực thi. R05 giữ grid và thermal terms, tính damper cho từng hàng j rồi dùng:

`P_rank_j = max(P_floor, P_j × max_z(d_jz)²)`

để tính fan term **trước argmin và trước so sánh OFF**. Hàng thắng vẫn được áp
phép trim R04. Supply setpoint, recirculation và ON/OFF được phép đổi vì hàng
thắng đổi; thermal equations, comfort weight và observer không được thay.
Tắt ranking_trim_enabled hoặc pressure_trim_enabled thì nhánh R05 gọi lại R04.

Ví dụ giải thích với **đơn vị surrogate đã có trọng số, số tự đặt**:

| Plan | Term khác | Fan trước trim | Tổng cũ | Fan sau trim | Tổng mới |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 10 | 20 | 30 | 5 | 15 |
| B | 18 | 6 | 24 | 5 | 23 |

Cost cũ chọn B, cost mới chọn A. Nếu OFF có cost 16 thì lựa chọn cũ là OFF,
lựa chọn mới là A. Ví dụ này chỉ giải thích cơ chế, không đo gain R05.

```mermaid
flowchart LR
  O[Observation và observer kế thừa] --> G[Grid và thermal terms kế thừa]
  G --> R[Định giá fan tại pressure sau trim]
  R --> W[Argmin và so sánh OFF]
  W --> T[Trim plan thắng bằng R04]
  T --> A[Plant và encode action kế thừa]
```

## 4. Diagnostic nên giải thích thế nào?

- rank_evaluations: số lần đi tới hàm xếp hạng, không phải toàn bộ 8640 bước.
- rank_changed: winner cũ/mới khác nhau **tại cùng trạng thái mà R05 đang gặp**;
  không phải so hai policy chạy riêng tại mọi timestep. Có thể gồm ON→ON.
- off_to_on: tập con rank_changed chuyển OFF thành ON.
- trimmed_plans: số plan ON thực sự được hạ pressure; phân biệt với eligible_plans.
- Guard/source mismatch hoặc thiếu arm làm kết quả không đủ để chấp nhận.

R05 cần kiểm nghiệm vì proxy tốt hơn chưa chắc reward tốt hơn: đổi plan làm
trajectory và observer đổi, có thể đổi reheat/gas/comfort. Chưa có ablation
đã chạy riêng observer/thermal/plant hoặc kiểm nhiều seed để quy nguyên nhân.

## 5. Câu hỏi A cần tự trả lời trước demo

1. Vì sao dùng max damper của mọi zone và bình phương, thay vì lấy trung bình?
2. P_floor chặn mức tiết kiệm ra sao? Khi nào không thể trim?
3. R04 giữ flow trong điều kiện nào, vì sao gas vẫn có thể tăng?
4. R05 sửa vị trí nào trong dispatch? Vì sao OFF cũng có thể đổi?
5. rank_changed chứng minh điều gì, và không chứng minh điều gì?

Nguồn repo: [R01](../research/nmindui_20261209/policy.py),
[R04](../research/nmindui_20261209/pressure_trim.py),
[R05](../research/nmindui_20261209/rank_trim.py),
[nmindui gốc](../research/nmindui_20261209/nmindui_original.py).
[Nguồn/AI](../research/nmindui_20261209/PROVENANCE.json).

## Chú giải để đọc mã theo thứ tự

Các ghi chú dưới đây giải thích mã sẵn có; không phải bước thay đổi thuật toán.

| Vị trí | Cách đọc và điều cần chú ý |
| --- | --- |
| `policy.py / Team3HeatBalancePolicy.reset` | Đọc lớp nền trước, rồi xem thao tác xóa `last_action` khi bắt đầu episode. |
| `pressure_trim.py / trim_pressure` | Đầu vào là áp suất và độ mở damper; kiểm điều kiện hợp lệ trước khi đọc công thức giảm áp suất. |
| `pressure_trim.py / _dispatch` | Theo plan của lớp cha, rồi đọc phần điều chỉnh áp suất và damper. Đây là chỗ nối R04 với R01. |
| `pressure_trim.py / experiment_diagnostics` | Các bộ đếm giải thích mức kích hoạt; không phải điểm reward. |
| `rank_trim.py / _rank_candidates` | R05 thử thay cách so sánh các phương án; vì có thể đổi winner nên không suy trajectory giữ nguyên. |
| `rank_trim.py / _trim_selected_plan` | Phân biệt bước chọn phương án với bước chuẩn bị phương án thực thi. |

Các ký hiệu thường gặp: `group` là nhóm phòng cùng AHU; `damper` là độ mở van gió;
`pressure` là áp suất; `coil` là tải cuộn trao đổi nhiệt; `OFF` là phương án tắt.
Tên biến tiếng Anh được giữ nguyên để tìm đúng vị trí trong source. Khi viết báo
cáo, dẫn tên hàm và nguồn thay vì chép lại toàn bộ controller.
