# R17 — điều chỉnh tradeoff điện–gas theo giờ

R15 dùng ELECTRIC_WEIGHT=1.9 ở mọi thời điểm. Reward công khai có giá điện
theo giờ/ngày và carbon theo giờ. R17 thay riêng hệ số này trên nền R15;
không đổi comfort penalty, margin, observer, targets hoặc các grid.

Ba lựa chọn: giữ 1.9; tính marginal cost+carbon theo lịch công khai; xây MPC
với dự báo giá và trữ nhiệt. Chọn marginal ratio để kiểm một giả thuyết rõ
ràng, tái dùng dispatcher; MPC cần mô hình tank/future demand chưa kiểm.

Với p là USD/kWh, c là kg CO2/kWh và E=80000, G=205000 W/AHU:

    D_cost = E*p_e + G*p_g
    D_carbon = E*c_e + G*c_g
    a_e = 0.2*p_e/D_cost + 0.2*c_e/D_carbon
    a_g = 0.2*p_g/D_cost + 0.2*c_g/D_carbon
    electric_weight = a_e/a_g

Số AHU và đổi đơn vị kWh/J triệt tiêu trong tỷ số. Chỉ dùng hour/day từ
observation hiện tại. Không có month nên p_g lấy trung bình 12 mức giá công
khai; không suy tháng từ ID/weather. Nếu thiếu clock metadata thì giữ 1.9.
Ví dụ weekday hour 0/6/12/18/19 cho hệ số khoảng
1.962912/2.069394/2.239609/2.180813/1.988788. Đây là tính toán từ priors.

Nguồn: ElectricityEnergyCost, NaturalGasEnergyCost và SetpointEnergyCarbonRegret
trong starter kit chính thức; gas source EIA
https://www.eia.gov/dnav/ng/hist/n3035ca3m.htm ; carbon public hourly profile
và PG&E tariff được dẫn trong electricity_energy_cost.py. Không thay reward.

Giới hạn: gas thật có tháng; ngày lễ weekday không nhận diện được từ hour/day; component settings có thể khác defaults; ranking
còn bỏ qua tank dynamics, pump coupling và horizon dài. Giữ comfort penalty
30,000 W/K để tách riêng tác động energy ratio; không tuyên bố objective trùng
reward đầy đủ. Hệ số tăng có thể làm comfort xấu hoặc tăng gas.

Kiểm tối thiểu: so công thức với cost/carbon model thật của repo, weekday/
weekend và biên giờ; flag-off identity; chỉ một observation update; phục hồi
hệ số khi lỗi; notebook/local equality. Sau đó đối chứng R15/R17 trên 5 ca
DEV-SMALL, 8640 bước mỗi arm, một worker/thread, cùng gate cũ. Không holdout.
Implementation/package AI-assisted, kế thừa nmindui Apache-2.0. Human hours
unknown. Simulator/Kaggle NOT RUN ở bản thiết kế.


## Sửa sau review độc lập

M31 dùng int(hour) nên clock float32 có thể chọn nhầm giờ trước đúng tại
biên. Bản sửa chỉ ghép các giá trị cách giờ nguyên không quá 1e-6 giờ
(3.6 ms) vào giờ đó, có modulo 24; các bước trước biên 5 phút vẫn giữ
giờ trước. Không round mọi thời điểm sang giờ gần nhất.

Khi chưa có mẫu clock, diagnostics bỏ hai extrema chưa tồn tại thay vì
ghi None; counter activation vẫn bằng 0. Không nới validator. Hai regression
đi qua public time-feature producer + float32 và producer diagnostics thật
đã tái hiện cả hai lỗi trước sửa. M31 giữ làm snapshot lịch sử; M32 mới là
gói sửa. Lượt r17-full-20261211-01 đã dừng INTERRUPTED trước khi sửa source;
không lấy nó làm bằng chứng cho revision mới.


## Kết quả bản sửa M32

Independent re-review PASS tại f52cdf2. Lượt -02 hoàn thành hai arm Fairbanks
8640 bước mỗi arm; loss tăng 3.9798160792609005e-6, phạt comfort tăng
2.167152504092937e-5 (3.085%). Cả loss/comfort gate đều trượt. Phần cost
và carbon giảm không bù được comfort. Dừng sớm, loại bản R17 này; không
tính mean năm ca. Xem R17_RESULTS.json. User yêu cầu dừng sau vòng hiện tại
để review; không chạy candidate tiếp theo. Kaggle NOT_SUBMITTED.
