# Nâng cấp HeatTrim V2 (4 bậc Ablation H0–H3): Thiết kế đề xuất cho 1 bài nộp thống nhất

- **Ngày lập đề xuất:** 10/12/2026 (Asia/Ho_Chi_Minh).
- **Nền đối chiếu:**
  - `main`: `c8e58b788d3825d27d7ad3557e63ad564d697fbf` (bao gồm hạ tầng B01–B04, `member_a` và mốc tham chiếu `R01`).
  - Nguồn `HeatTrim` gốc của nhóm: `feature/c-safe-baseline` tại `fca98ac7c7de2aafb0add31de0d31cc7d5215e30` (chỉ trích đúng 12 module portable theo danh sách `team_tools/build_kaggle_heat_trim.py`, tuyệt đối không gộp thư mục `artifacts/`).
  - Nguồn tham khảo lớp tối ưu Điện–Carbon: `feature/thermoshift-energy-opt` tại `ac3e07c`.
- **Trạng thái hiện tại:** `PROPOSED_FOR_TEAM_REVIEW`. Toàn bộ mã nguồn mới (`H1`–`H3`), bài kiểm thử mới, lượt chạy mô phỏng mới và bài nộp Kaggle mới hiện ở trạng thái **`NOT RUN`**.

---

## 1. Mục tiêu và Bài toán cần giải quyết

Nhóm cần **một bài nộp duy nhất (single unified submission)** trước hạn khóa kỹ thuật **20:00 ngày 11/12/2026** (và hạn nộp báo cáo **23:30 ngày 14/12/2026**) thỏa mãn đồng thời 2 yêu cầu:

1. **Đóng góp học thuật & ML rõ ràng, không trùng lặp với các nhóm chỉ tích hợp nguyên bản `nmindui`:** Phát triển trực tiếp từ dòng sản phẩm `HeatTrim` tự xây của nhóm, chẩn đoán chính xác các lỗi vật lý/ML trong mã nguồn cũ, nâng cấp theo 4 bậc có cờ bật/tắt độc lập (`H0 -> H1 -> H2 -> H3`) để chứng minh định lượng từng cơ chế đóng góp bao nhiêu % giảm loss, kèm kiểm chứng tổng quát hóa ngoài phân phối (OOD) trên tòa nhà mới `building_0500` (`generated_dev`) đối chiếu với thất bại của Offline ML (`B04 Ridge`).
2. **Giữ sức cạnh tranh cao trên bảng xếp hạng Kaggle:** Khắc phục triệt để khoảng cách hiệu năng giữa `HeatTrim` cũ (public lịch sử `~0.02403`) và trần SOTA cộng đồng (`R01` local `0.011331`, upstream public quan sát `0.00953`), đồng thời giải quyết hơn **98% phần loss còn lại ở Cost và Carbon** để hướng tới mục tiêu `loss <= 0.00936`.

> **Quan hệ với kế hoạch `c8e58b7` trên `main`:** Tài liệu này là phương án nâng cấp thay thế/mở rộng để 3 thành viên A/B/C review và chốt **một lộ trình chung duy nhất** (không chạy song song hai bài nộp rời rạc). Các tệp kế hoạch `2026-12-10-zone-plant-preheat*.md` trên `main` được giữ nguyên không chỉnh sửa để cả nhóm đối chiếu minh bạch trước khi quyết định.

---

## 2. Chẩn đoán kỹ thuật từ mã nguồn thực tế (`HeatTrim` `fca98ac` & `R01`)

Đối chiếu trực tiếp mã nguồn `HeatTrim` trên nhánh `feature/c-safe-baseline` (`fca98ac`) và kết quả phân rã loss của `R01` (`team/research/nmindui_20261209/evidence/R01_FULL_RESULTS.json`) cho thấy **5 điểm nghẽn cụ thể trong code**:

1. **Rớt mô hình bù trễ ở khí hậu băng giá & thiếu thành phần tải nền/quán tính tường (`hvac_unified_policy.py`, `hvac_response_kernel.py`):**
   - `HeatTrim` thực chất đã có bộ ước lượng hồi quy tuyến tính đệ quy 3 đặc trưng biên dịch bằng Numba (`FastLagResponse` trong `team_tools/hvac_response_kernel.py`, hệ số quên `0.995`).
   - Tuy nhiên có 2 lỗi thiết kế:
     - Trong `UnifiedDispatchPolicy.get_action()`, khi nhiệt độ khí trộn `mixed < 279 K` (`mode == "extreme"` — xảy ra xuyên suốt mùa đông Fairbanks), hệ thống **ngắt bỏ `FastReadbackPolicy` (có bù trễ và đọc lưu lượng thực)** để chuyển về `WaterResetAdaptivePolicy` (mô hình 1 bước không có kernel bù trễ).
     - Trong `_fit()` và `_project()` của `FastLagResponse`, mô hình không có số hạng tải nhiệt nội sinh theo chế độ có người/không người (`load`) và không có trạng thái tích nhiệt khối tường (`mass`), khiến quỹ đạo dự báo luôn kéo thẳng nhiệt độ phòng trôi về nhiệt độ ngoài trời `outside`, gây dự báo quá lạnh vào mùa đông.
2. **Khóa cứng tỷ lệ gió hồi ở mức trần `70%` — tắt hoàn toàn làm mát miễn phí (`hvac_adaptive_readback.py`, dòng 120):**
   - Trong `ReadbackDispatchPolicy.get_action()`, lệnh gió hồi bị gán cứng `cont[ctrl["recirc_idx"]] = 0.4` (tương ứng `0.70` native), nghĩa là ở toàn bộ chế độ `normal` (`warm` và `heating`), hệ thống **không bao giờ mở thêm gió tươi để làm mát miễn phí (economizer)** ngay cả khi trời ngoài mát hơn trong phòng.
3. **Khóa cứng áp suất bơm nước nóng ở mức tối đa `20 bar` trong chế độ `normal` (`hvac_adaptive_readback.py`, dòng 127):**
   - Lớp hạ áp bơm `WaterResetAdaptivePolicy` (`reset_water_pressure`) chỉ bọc quanh `self.cold` (`mode == "extreme"`). Khi chạy ở `self.normal` (`heating` hoặc `warm`), chỉ cần bất kỳ phòng nào có `heat_need > 0`, dòng `cont[self.water_pressure_idx] = 1` ép bơm nước nóng chạy tối đa `20 bar`, gây lãng phí điện bơm lớn ở Denver, Atlanta và giao mùa.
4. **Hàm mục tiêu điều phối dùng hệ số phạt giả định (proxy) trên lưới thô 25 điểm (`hvac_dispatch_kernel.py`):**
   - Hàm `_search()` chỉ duyệt 25 cặp `(PRESSURE, SUPPLY_SETTING)` với `mixed` cố định bên ngoài, dùng trọng số tĩnh `water_price = 0.025`, `fan_price = 0.12`, không phản ánh bảng giá điện theo giờ (TOU), cường độ phát thải CO₂ lưới điện theo giờ, điểm hòa trộn không chạy máy lạnh (`zero-chiller economizer r*`), công suất bơm, và không hạ liên tục áp suất tĩnh AHU xuống ngưỡng tối thiểu đủ cấp cho các phòng đang hoạt động (`p_exact`).
5. **Điểm yếu chung về lịch vận hành, biên nhiệt và nhiệt dư cuối ngày (tồn tại ở cả `HeatTrim` cũ lẫn bản gốc `nmindui V2`):**
   - Trên `R01`, phạt tiện nghi (Comfort) đã gần bằng `0` (`0.000715` ở Fairbanks; `< 0.000073` ở 4 khí hậu còn lại), trong khi **Cost + Carbon chiếm hơn 98% tổng loss** (riêng Fairbanks `loss = 0.042412` thì Carbon là `0.029694`, Cost là `0.012003`).
   - Nguyên nhân: bật đón đầu (`preheat`) đồng loạt cho toàn tòa nhà thay vì theo từng AHU; giữ biên đệm an toàn quá dày cho các phòng ít nhiễu; thiếu độ trễ khi tắt AHU (`off_hysteresis`); `HeatTrimPolicy` mặc định `setback=False` và giữ `comfort_weight = 0.35` cả ban đêm; chưa cắt lò hơi sớm vào cuối ngày làm việc để tận dụng nhiệt dung nước nóng còn tích trong đường ống (`eod_boiler_cutoff`).

---

## 3. Kiến trúc thống nhất 4 bậc (`HeatTrimV2` Ladder: `H0 -> H1 -> H2 -> H3`)

Toàn bộ thử nghiệm nằm trong **một họ controller thống nhất** với các cờ bật/tắt rõ ràng để phục vụ trực tiếp việc đo Ablation và chọn bản phát hành cuối cùng:

| Bậc / Policy key | Tên lớp | Thay đổi kỹ thuật chính so với bậc ngay trước | Mục đích khoa học & Vấn đáp |
| :--- | :--- | :--- | :--- |
| **`H0`** / `heattrim_h0` | `HeatTrimH0Policy` | Bản `HeatTrimPolicy` gốc trích sạch 12 module portable từ `fca98ac` (không sửa thuật toán). | Xác lập mốc nền `HeatTrim` đầu tiên có đủ **5 ca × 8.640 bước** trên `DEV-SMALL` cùng SHA simulator hiện tại. |
| **`H1`** / `heattrim_h1` | `HeatTrimH1NativeFixPolicy` | Sửa trực tiếp 3 lỗi nội tại trên chính engine `HeatTrim`: (1) áp dụng `reset_water_pressure` cho mọi chế độ thay vì ghim `20 bar` ở `normal`; (2) mở điều chế economizer khi làm mát (`outside < return`) thay cho hằng số `recirc = 0.4`; (3) giữ bộ ước lượng bù trễ xuyên suốt khí hậu lạnh kèm bật `setback` ngoài giờ khi tòa nhà trống và chuẩn hóa `reset()`/copy action. | Chứng minh **100% cải tiến tự thân trên code gốc `HeatTrim` của nhóm** trước khi áp dụng cơ chế từ tài liệu/bài mẫu ngoài. |
| **`H2`** / `heattrim_h2` | `HeatTrimH2PhysicsDispatchPolicy` | Nâng cấp 2 lõi tính toán (kế thừa có chọn lọc cơ chế cân bằng nhiệt Apache-2.0 và mở rộng hàm kinh tế–carbon của nhóm): (1) **Observer trực tuyến bù trễ 1 bước có tải nền `load` + quán tính tường `mass`** và kẹp biên cold-start; (2) **Điều phối đồng thời AHU+VAV** trên lưới `(pressure, SAT, recirc)` bổ sung điểm **zero-chiller economizer `r*`**, hàm mục tiêu khớp **giá điện TOU theo giờ + CO₂ lưới điện theo giờ + gas + bơm**, và **hạ áp suất tĩnh liên tục `p_exact`**. | Bước nhảy hiệu năng chính đưa nền nhóm từ vùng `~0.02` xuống vùng `~0.011`; chứng minh vai trò của Online Adaptation và hàm mục tiêu khớp kinh tế–carbon. |
| **`H3`** / `heattrim_h3` | `HeatTrimH3FullOptPolicy` | Bổ sung lớp điều phối thông minh theo lịch & trạng thái phòng: (1) **`per_ahu_preheat`** (đón đầu độc lập từng AHU, kết nối trực tiếp giả thuyết phối hợp zone–plant của nhóm); (2) **`adaptive_margin`** theo độ nhiễu từng phòng + **`off_hysteresis`** chống bật/tắt AHU giật cục; (3) **suy đoán và thả nổi phòng trống (`occupancy_release`)** từ `num_occupants` + tín hiệu nhiệt; (4) **`eod_boiler_cutoff`** tắt lò hơi sớm cuối ca tận dụng nhiệt tích trữ đường ống; (5) cờ kiểm chứng riêng `persistent_shortfall_enabled` (chỉ bật nếu qua gate đối chứng). | Bản ứng viên nộp Kaggle cuối cùng: khắc phục chính các điểm yếu Cost/Carbon của bài mẫu cộng đồng để cạnh tranh mốc `<= 0.00936`. |

### Hợp đồng bất biến (Contract Invariants) cho mọi bậc `H0`–`H3`

1. **Không đụng mã nguồn chính thức:** Không sửa bất kỳ tệp nào trong `smart_buildings/`, `score_leaderboard.py`, `pyproject.toml`, `uv.lock`, `LICENSE` hoặc `NOTICE`.
2. **Thích ứng hoàn toàn qua metadata:** Mọi chỉ số cảm biến, chỉ số lệnh, phép chuẩn hóa và ánh xạ `room -> VAV -> AHU` đều đọc động từ `building_meta_data` và `action_spec`. Không hardcode ID tòa nhà, tên trạm thời tiết hay độ dài vector.
3. **Không dùng thông tin ẩn hoặc tương lai:** Chỉ sử dụng vector `obs` hiện tại và lịch sử `(obs, action)` đã qua trong cùng episode. Không truy cập biến nội bộ của simulator, không gọi mạng hay API LLM khi suy luận.
4. **An toàn kiểu dữ liệu & bộ nhớ:** `get_action(obs)` không sửa mảng `obs` đầu vào; trả về `continuous_action` kiểu `float32` nằm trong `[-1.0, 1.0]` (không có `NaN`/`Inf`) và `discrete_action` kiểu `int32` thuộc `{0, 1}`.
5. **Cô lập trạng thái qua `reset()` và Flag-Off Identity:**
   - Gọi `reset()` phải xóa sạch mọi trạng thái tích lũy (`trim`, bộ đệm lệnh trễ, hiệp phương sai/tham số online, `last_action`, bộ đếm preheat/boiler) sao cho chạy lại từ `reset()` khớp từng bit (`BIT_EXACT`) với một instance khởi tạo mới.
   - Khi tắt các cờ nâng cấp của bậc sau, đầu ra phải khớp chính xác với bậc ngay trước trên chuỗi observation kiểm thử.

---

## 4. Ma trận Minh bạch Nguồn gốc, Bản quyền và Đóng góp (Attribution Matrix)

Để bảo đảm liêm chính học thuật tuyệt đối khi báo cáo và vấn đáp môn Machine Learning, mọi thành phần trong bài nộp phải được khai báo đúng nguồn gốc:

| Thành phần | Nguồn gốc & Giấy phép | Phân loại trong báo cáo |
| :--- | :--- | :--- |
| Simulator, hàm chấm điểm, baselines `pid` / `pid_water`, metadata APIs | Official Smart Buildings Starter Kit (`1fb75606d12e016463fbc63de704967c5b2bf9d5`), Apache-2.0 | Mã nguồn nền chính thức (giữ nguyên 100%). |
| Hạ tầng kiểm toán dữ liệu, runner `DEV-SMALL`, corpus 51.840 bước, chẩn đoán `B04 Ridge` | Thành viên B phát triển trong repo nhóm (AI-assisted bởi Codex/ChatGPT) | Đóng góp hạ tầng dữ liệu, kiểm chứng và chẩn đoán OOD của nhóm. |
| Bộ điều khiển VAV 2 nấc + PI anti-windup (`member_a`) & 12 module `HeatTrim` gốc (`H0`) | Thành viên A & C phát triển trong repo nhóm (`3dd6b3a`, `fca98ac`; AI-assisted) | Nền điều khiển tự xây ban đầu của nhóm. |
| Các bản vá lỗi nội tại `H1` (hạ áp bơm toàn chế độ, mở economizer cho `ReadbackDispatch`, thống nhất lag-RLS mùa lạnh + setback) | Nhóm thiết kế và triển khai mới từ kết quả audit mã nguồn `fca98ac` | **Đóng góp kỹ thuật tự chủ của nhóm trên nền `HeatTrim`.** |
| Cấu trúc nhận dạng cân bằng nhiệt bù trễ 1 bước + `mass`, lưới điều phối vật lý AHU–VAV và logic suy đoán phòng trống cơ sở trong `H2`/`H3` | Học hỏi và chuyển thể từ `nmindui / SmartBuildingbynmindui V2` (`scriptVersionId=376604497`, Apache-2.0, giữ nguyên `LICENSE`/`NOTICE` và ghi rõ trong `PROVENANCE.json`) | **Kế thừa có ghi nguồn hợp lệ (Apache-2.0)** — tuyệt đối không nhận là thuật toán do nhóm tự phát minh từ đầu. |
| Hàm mục tiêu kinh tế–carbon theo giờ (`exact_tou_dispatch`), điểm `zero-chiller economizer r*`, hạ áp tĩnh liên tục `p_exact`, công suất bơm, `per_ahu_preheat`, `adaptive_margin`, `off_hysteresis`, `eod_boiler_cutoff` và thực nghiệm Ablation 4 bậc + OOD `building_0500` | Nhóm thiết kế, tinh chỉnh và kiểm chứng đối chứng trên hệ thống thống nhất | **Đóng góp cải tiến & thực nghiệm khoa học trọng tâm của nhóm** nhằm giải quyết >98% loss Cost/Carbon còn lại. |

---

## 5. Tiêu chuẩn Thực nghiệm, Ngân sách Thời gian và Ranh giới Bằng chứng

1. **Phễu thực nghiệm 2 tầng (tiết kiệm ngân sách CPU trước 20:00 ngày 11/12):**
   - **Tầng 1 — Sàng lọc nhanh (288 bước = 1 ngày, ~60–90 giây):** Chạy trên 2 kịch bản khắc nghiệt đối cực `building_train_1/fairbanks_1` (lạnh cực đoan) và `building_train_4/phoenix_8` (nóng sa mạc). Chỉ dùng để phát hiện lỗi logic, kiểm tra tốc độ suy luận (`< 5 ms/bước`) và loại sớm các cờ con làm hỏng Comfort hoặc tăng vọt năng lượng. **Cấm dùng điểm 288 bước làm kết luận thắng/thua trong báo cáo.**
   - **Tầng 2 — Điểm chuẩn đối chứng (`DEV-SMALL`: đúng 5 kịch bản × 8.640 bước):**
     - Danh sách cố định từ `configs/benchmark_manifest.yaml`: `building_train_1/fairbanks_1`, `building_train_2/denver_8`, `building_train_4/phoenix_8`, `building_train_5/atlanta_6`, `building_train_7/singapore_6`.
     - Chạy tuần tự `workers = 1`, giới hạn luồng số học `threads = 1`, cùng mã nguồn đã pin SHA, mỗi lượt một `experiment_id` mới không ghi đè.
     - Công thức điểm: `loss_s = abs(total_reward_s / 8640)`, `mean_loss = mean(loss_s)` với trọng số bằng nhau cho 5 kịch bản, tách rõ 3 thành phần đóng góp `comfort_loss`, `energy_loss`, `carbon_loss`.
2. **Kiểm chứng Tổng quát hóa ngoài phân phối (OOD Generalization cho môn ML):**
   - Sử dụng tòa nhà sinh mới **`building_0500`** trong tập `generated_dev` (ví dụ `building_0500/atlanta_4` và `building_0500/fairbanks_3` nếu đã chuẩn bị qua `team_tools.prepare_scenarios`) để so sánh trực tiếp khả năng thích ứng trực tuyến (`H0` vs `H3`) trên layout chưa từng thấy, đặt cạnh bằng chứng `B04 Ridge` thua persistence trên 111/120 phòng của chính `building_0500`.
   - Tập **`frozen_holdout` tiếp tục đóng hoàn toàn**.
3. **Quy tắc cắt giảm an toàn khi thiếu ngân sách chạy máy (Cut-line Rule):**
   - Ưu tiên bắt buộc số 1: Đủ 5 ca × 8.640 bước cho **`H0`**, **`H1`** và **`H3`** (15 full episodes, ~2 đến 2.5 giờ chạy máy) để đảm bảo có đủ mốc gốc, mốc tự sửa thuần `HeatTrim`, và bản nộp cuối cùng.
   - Ưu tiên số 2: Đủ 5 ca × 8.640 bước cho **`H2`** (+5 full episodes, ~45 phút) để khép kín bậc thang 4 nấc.
   - Ưu tiên số 3: Chạy full 8.640 bước OOD trên `building_0500` và đóng gói notebook nộp Kaggle xác minh `BIT_EXACT`.
   - Nếu bất kỳ bậc nào thiếu dù chỉ 1/5 kịch bản khi hết giờ, phải ghi trạng thái `INCONCLUSIVE` và `mean_loss = null`, không lấy trung bình 3 hoặc 4 ca để so với mean 5 ca.
4. **Kỷ luật ghi nhận thời gian và AI:**
   - Ghi riêng `wall_time_seconds` và `cpu_core_hours` đo từ tiến trình thực tế; `person_hours` giữ `UNKNOWN` trừ khi thành viên tự ghi nhật ký giờ làm thật.
   - Ghi rõ vai trò công cụ AI hỗ trợ lập trình/kiểm thử/phân tích; không suy đoán mức dùng AI hoặc chữ ký phê duyệt của thành viên khác.
