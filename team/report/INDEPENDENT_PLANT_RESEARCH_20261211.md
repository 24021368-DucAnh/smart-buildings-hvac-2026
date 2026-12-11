# Nghiên cứu độc lập: vì sao giảm nhiệt độ nước có thể làm tốn năng lượng hơn?

Ngày 11/12/2026. **Đã chạy mô phỏng plant nhỏ, không chạy thêm building benchmark.** R04 vẫn baseline; controller R08, CPU package và M18 không đổi. Chưa có kết quả full R08 hoặc bằng chứng đạt 0.00938.

## Kết quả có ích ngay

Một ngưỡng pressure không tự xác định được water target tối ưu về kinh tế. Với cùng nhiệt cấp ra, nước nóng hơn làm giảm flow/pressure và điện pump, nhưng tăng standing loss của bồn. Tải thấp và tải cao chọn target khác nhau. Tuy nhiên, ngay cả chọn target tối ưu ở trạng thái ổn định cũng có thể kém khi tải thay đổi, vì bồn tích trữ nhiệt và không đổi nhiệt độ ngay theo setpoint.

Mình đã chạy **4 profile × 4 lịch điều khiển nước = 16 ca**, tổng 0,579 giây wall time, 0,546875 giây CPU. **49 tests pass**, gồm19 tests mới và30 tests accounting trước đó;14 cảnh báo Pyparsing từ dependency. Đây là kiểm cơ chế trên tải nhân tạo, không phải16 episode DEV/Kaggle.

![Synthetic plant trade-off](plant_microbench_20261211/plant_tradeoff.png)

| Profile nhân tạo | Greedy chọn target theo công suất ổn định: giảm equivalent energy so với threshold schedule | Kết luận trong thí nghiệm |
|---|---:|---|
| Không tải24 giờ | 0.00000% | Hai lịch giống nhau khi reset đúng |
| 8 coil, mỗi coil16 kW liên tục24 giờ | +0.07264% | Nước350 K giảm điện pump đủ bù tăng loss |
| 8 coil×8 kW, chỉ8–16h | −0.02702% | Chọn target theo tải hiện tại chưa đủ |
| 8 coil×16 kW lúc8–12h;8 kW lúc12–16h | −0.01550% | Cần xét động học và thời điểm dùng nhiệt |

Equivalent energy ở đây là `gas_J + 1.9*pump_electric_J`. **Không là normalized reward, không có fan/chiller/comfort và không đổi thành phần trăm điểm leaderboard.** Phần trăm dùng toàn bộ profile cộng đoạn recharge chung, không chỉ đoạn đang heating. Không lấy trung bình4profile để báo gain tổng quát.

## A — Công thức và bản chất vật lý

Các class `Boiler`, `HotWaterSystem`, `WaterPump` của starter kit được gọi trực tiếp, không sửa source. Giả định đã cố định trước chạy: bồn1.5 m³, heating0.5 K/phút, ambient270 K, hiệu suất pump0.98, header resistance0, valveKv0.108 m³/h, bước 300 s. Coil/supply là mảng nhân tạo; không mở holdout hoặc đưa simulator internals vào policy.

Với nhiệt yêu cầu `q_i`, supply air `s_i`, water sensor `T` và `K=125.4 W/K`, phép phân phối nước kế thừa tính:

```text
want_i = q_i / [K * max(T-s_i,1)]
p_bar = clip(1.03 * max_i(want_i)^2,0,20)
valve_i = clip(want_i/sqrt(p_bar),0,1)
flow = sum_i(Kv*valve_i)*sqrt(p_bar)/3600
Ppump = 100000 * p_bar * flow / efficiency
```

Hệ số 100000 đổi bar sang Pascal; bỏ đổi đơn vị này sẽ sai công suất. Header resistance khác0 hoặc saturation cần mô hình tương ứng. Tool kiểm delivered heat: điểm không cấp đủ nhiệt bị loại khỏi frontier và không được coi là một lần tiết kiệm hợp lệ.

Để thấy bản chất, xét `n`coil cùng `q`, cùng supply `S`, chưa saturation và luôn cấp đủ nhiệt:

```text
Ppump(T) = A/(T-S)^3
A = 100000*1.03*n*q^3 / (efficiency*rho_water*cp_water*K^2)
Qloss(T) = UA*(T-Tambient), UA ≈ 6.25084 W/K
Jsteady(T) = n*q + UA*(T-Tambient) + electric_weight*A/(T-S)^3
dJsteady/dT = UA - 3*electric_weight*A/(T-S)^4
Tstar_unconstrained = S + (3*electric_weight*A/UA)^(1/4)
```

Đây là suy ra trong mô hình đơn giản nêu trên, không phải công thức điều khiển building đã được kiểm. Với supply294 K và weight1.9, unconstrained targets lần lượt304.39 K cho1 coil×2 kW;377.14 K cho8 coil×16 kW;417.54 K cho39 coil×16 kW. Vì search domain310..350 K và hydraulic constraints, grid minima lần lượt310 K/350 K/350 K. Không áp dụng các target ngoài miền vào action.

Ba weight 1.81335/1.9/2.34598 đều cho cùng target minimum ở từng tải đã thử. Cấu trúc objective phụ thuộc weight, nhưng thí nghiệm này **không quan sát được sự đổi optimum khi đổi weight trong khoảng đó**. Quan sát rõ sự đổi optimum giữa các tải. Không gọi pressure 9 là optimum hoặc giới hạn an toàn vật lý; trong controller đó là ngưỡng kích boost.

Đóng góp A: xác định đúng biến trao đổi giữa nhiệt và thủy lực, công thức marginal và miền áp dụng; giúp tránh sửa ngưỡng theo cảm giác. Code/phân tích có Codex hỗ trợ, không tự nhận cá nhân A đã viết hoặc đo giờ công.

## B — Kiểm chứng và tránh tiết kiệm giả do xả bồn

Model bồn có phương trình:

```text
C*(T_next-T)/dt = Qburner - Qdelivered - Qloss
C = rho_water*cp_water*V = 6.27 MJ/K
gas_J = delivered_heat_J + standing_loss_J + C*(Tfinal-Tinitial)
```

Chỉ hạ target có thể dùng nhiệt đã tích trong bồn, làm gas tức thời giảm mà chưa tiết kiệm cả chu kỳ. Vì vậy mọi variant bắt đầu332 K và nhận **16 bước cuối cùng giống nhau: zero draw, target350 K**. Đoạn này cố định trước chạy, tính cả gas và thời gian, không là feature nhìn trước của controller. Cả 16 ca cấp đủ requested heat và kết thúc350 K. Tất cả có cùng storage gain112.86 MJ = 31.35 kWh. Residual năng lượng tuyệt đối lớn nhất6.11e-5 J trên toàn episode.

Khi delivered heat và hai đầu storage bằng nhau, chênh lệch gas chỉ còn chênh lệch standing loss. Điều này giải thích vì sao chỉ đổi water target không tự giảm nhiều phần useful heat cấp cho building. Muốn giảm phần gas đó phải giảm nhiệt cấp không cần thiết hoặc thay đổi trajectory một cách vẫn bảo đảm comfort; mô phỏng này chưa chứng minh cách nào làm được.

Review độc lập phát hiện `heat_clock=0` trong bản tool đầu chưa giống reset R04 (`10**6`, `boost_until=-1`). Đã tái hiện bằng test fail với reference từ official Boiler, sửa tool và chạy lại. Source-01 giữ local với quyết định superseded, không dùng bảng so sánh của nó. Một lỗi setup pump bị HWS constructor reset cũng đã bị unit test bắt và sửa trước run01. Không sửa controller hoặc official model để tests pass.

Source cuối chạy là commit `7884591`; [checks](plant_microbench_20261211/CHECKS.json) ghi canonical source/test hashes, JUnit/log hashes, runtime và giới hạn. [Kết quả gốc](plant_microbench_20261211/PLANT_RESULTS.json) và [receipt](plant_microbench_20261211/RUN_RECEIPT.json) được giữ nguyên byte. Deferred minor: chưa có riêng unit scheduling đúng tại pressure 9 bar; đã kiểm hydraulic pressures hai phía ngưỡng và regression initial idle. Không suy từ suite này rằng mọi building contract đã được kiểm.

Đóng góp B: biến giả thuyết thành thí nghiệm có cùng điều kiện nhiệt, phân rã gas/pump/loss/storage, bắt sai baseline và giữ nguồn kết quả. Đây là đóng góp về phương pháp kiểm chứng, chưa là score gain.

## C — Hướng phát triển và điều kiện tích hợp

Không phát hành R09 chỉ dựa trên greedy frontier vì hai profile thay đổi tải đang kém. Không phát hành notebook prediction mới cho mốc này; M18 giữ đúng prediction source/hash trước đó.

Hướng đáng nghiên cứu kế tiếp là **chọn water target theo tổng gas+pump trong một khoảng thời gian và trạng thái tích nhiệt**, thay cho một ngưỡng pressure cố định hoặc tối ưu instantaneous watts. Nếu phát triển, cần tải dự báo từ current/past observations, sai số dự báo được kiểm, constraints về delivered heat/comfort, và xử lý terminal storage. Thí nghiệm hiện tại chưa thực hiện MPC hoặc xác định horizon tối ưu. Việc giảm useful heating demand vẫn là nhánh khác cần xem comfort/occupied windows, không cắt nhiệt mù.

Thứ tự quyết định hôm nay: audit full R04/R08 khi có; đọc activation/components và các ca regression; chỉ xét candidate tiếp khi có cơ chế cụ thể cùng khả năng chạy đủ đối chứng. Nếu không đủ bằng chứng hoặc thời gian, giữ R04. Không dùng microbenchmark để bỏ original gates hoặc dự đoán0.00938.

Prior art hỗ trợ việc xét chung supply temperature, differential pressure, heat loss và thermal storage: Giraud và cộng sự, 2017, [SciSpace record](https://scispace.com/papers/optimal-control-of-district-heating-systems-using-dynamic-3vhld4msu1), [nguồn hội nghị](https://ep.liu.se/en/conference-article.aspx?Article_No=14&issue=132&series=ecp). Đã đọc abstract/metadata từ SciSpace và nguồn hội nghị; không tái hiện paper hoặc chuyển mức cải thiện của hệ district heating sang bài thi này. Đây là vận dụng kiến thức đã có, không nhận novelty quốc tế.

Đóng góp C: giữ experiment và deployment tách biệt, bộ kết quả nhỏ có thể kiểm lại, diagram/giải thích và trạng thái release rõ ràng. Tất cả code mới chỉ nằm trong tool nghiên cứu, không tham gia server inference.

```mermaid
flowchart LR
  Q[Fixed synthetic heat requests] --> P[Official pump + valve equations]
  P --> H[Delivered heat / unmet heat check]
  H --> B[Official boiler energy balance]
  B --> E[Gas + pump + loss + storage accounting]
  E --> T[Common final recharge and checks]
  T --> D[Mechanism evidence only]
  R[Pending full R04/R08 building results] --> G[Original audit and promotion gates]
  D --> G
```

## Chạy lại độc lập

`python -B -m team_tools.plant_microbench --output artifacts/my-new-plant-run` dùng thư mục mới. [Source](../../team_tools/plant_microbench.py), [tests](../../tests/test_plant_microbench.py), [reproduction/plot recipe](plant_microbench_20261211/README.md). Không cần Kaggle/GPU/Ollama cho bài kiểm cơ chế này. Đã chạy lại từ checkout sạch tại commit `7884591`, không cần generated data, kết quả giống từng byte trong 0,657 giây. Không cần user chạy lại lượt này; giữ lượt full hiện có.
