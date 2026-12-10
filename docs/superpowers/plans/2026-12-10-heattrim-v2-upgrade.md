# Kế hoạch Triển khai HeatTrim V2 (H0–H3) — 1 Bài nộp Thống nhất cho A/B/C

- **Mục tiêu:** Cả 3 thành viên A, B, C phối hợp trên **cùng một bài nộp thống nhất (`HeatTrimV2`)**, phát triển từ nền `HeatTrim` của nhóm qua 4 bậc kiểm chứng (`H0 -> H1 -> H2 -> H3`), vừa giữ sức cạnh tranh xếp hạng Kaggle (`<= 0.00936`) vừa có chuỗi Ablation + OOD rõ ràng để báo cáo và vấn đáp môn Machine Learning.
- **Tài liệu thiết kế khóa giao diện:** [2026-12-10-heattrim-v2-upgrade-design.md](../specs/2026-12-10-heattrim-v2-upgrade-design.md).
- **Mốc thời gian đề xuất:**
  - Khóa mã nguồn & kết quả thực nghiệm: **20:00 ngày 11/12/2026** (Asia/Ho_Chi_Minh).
  - Đọc hiểu chéo toàn bộ hệ thống, vẽ biểu đồ, viết báo cáo & tập vấn đáp: **12/12 – 14/12/2026** (hạn nộp báo cáo **23:30 ngày 14/12/2026**).
- **Trạng thái hiện tại:** Đây là kế hoạch đề xuất để 3 thành viên review và thống nhất; **chưa chạy code, kiểm thử hay mô phỏng mới**.

---

## 1. Phân công Vai trò 3 Thành viên (Khớp mô hình 1 Tích hợp/Ranking + 2 Nghiên cứu/Kiểm chứng)

Cả 3 thành viên làm chung trên **một nhánh phát triển duy nhất** (ví dụ `feature/heattrim-v2`), hướng tới **một bài nộp duy nhất**:

| Thành viên | Vai trò trong đội hình | Phần sở hữu chính & Đầu ra bắt buộc |
| :--- | :--- | :--- |
| **Thành viên C (Dũng)** | **Tích hợp Kiến trúc, Tối ưu Plant/Kinh tế–Carbon & Leo Ranking Kaggle** *(1 người chuyên tích hợp & ranking)* | - Trích sạch 12 file portable của `HeatTrim` gốc từ `fca98ac` làm mốc `H0` (không lấy `artifacts/`).<br>- Xây khung hợp nhất `team/policy/heattrim_v2_policy.py` điều phối 4 bậc `H0/H1/H2/H3` và `team/evaluate_heattrim_v2.py`.<br>- Phát triển lõi điều phối cấp nhà máy ở `H2` & `H3`: hàm mục tiêu khớp giá điện TOU + CO₂ theo giờ, điểm `zero-chiller economizer r*`, hạ áp suất tĩnh liên tục `p_exact`, công suất bơm và cắt lò hơi cuối ca `eod_boiler_cutoff`.<br>- Đóng gói notebook tự chứa duy nhất cho bản thắng cuối, kiểm chứng `BIT_EXACT` và phụ trách nộp/theo dõi điểm Kaggle. |
| **Thành viên A** | **Nghiên cứu Cải tiến Tầng Phòng (VAV), Online Observer & Lịch Preheat/Margin** *(Người nghiên cứu & phát triển #1)* | - Triển khai gói sửa lỗi nội tại `H1` trực tiếp trên nền `HeatTrim`: hạ áp bơm cho mọi chế độ, gỡ khóa cứng `recirc = 0.4` để bật economizer khi trời mát, giữ lag-RLS ở khí hậu cực lạnh kèm `setback` khi tòa nhà trống, chuẩn hóa `reset()` và không sửa in-place `obs`/`action`.<br>- Triển khai bộ nhận dạng nhiệt trực tuyến bù trễ 1 bước có tải nền `load` + quán tính tường `mass` (`H2`) và cụm điều khiển biên nhiệt phòng ở `H3` (`per_ahu_preheat`, `adaptive_margin`, `off_hysteresis`, `occupancy_release`, cờ đối chứng `persistent_shortfall_enabled`).<br>- Viết bộ unit tests kiểm chứng hợp đồng, `reset()` và flag-off parity giữa các bậc. |
| **Thành viên B** | **Cổng Kiểm duyệt Thực nghiệm (Gatekeeper), Ablation 4 Bậc & Phân tích ML/OOD** *(Người nghiên cứu & kiểm chứng #2)* | - Xây driver `team_tools/run_heattrim_v2.py` và bổ sung khóa bảo vệ provenance cho `team/evaluate_heattrim_v2.py` trong `team_tools/run_batch.py` & `team_tools/assemble_benchmark.py`.<br>- Vận hành phễu kiểm chứng 2 tầng: sàng lọc nhanh 288 bước (Fairbanks + Phoenix) để duyệt/loại cờ con, sau đó chạy chuẩn `DEV-SMALL` (5 ca × 8.640 bước, `workers=1`) cho `H0`, `H1`, `H2`, `H3`.<br>- Chạy kiểm chứng tổng quát hóa OOD trên tòa nhà mới `building_0500` (`generated_dev`, giữ `frozen_holdout` đóng kín) để đối chiếu trực tiếp với `B04 Ridge`.<br>- Xuất `team/HEATTRIM_V2_RESULTS.json`, `team/HEATTRIM_V2_RESULTS.md` và 3 biểu đồ chuẩn ML cho báo cáo/slide. |

---

## 2. Bản đồ File và Quyền Sửa (Tránh xung đột Git)

| Owner | Đường dẫn file | Thao tác & Nội dung |
| :--- | :--- | :--- |
| **C** | `team_tools/hvac_*.py` (12 file portable từ `fca98ac`) | Trích nguyên vẹn ở bước khởi tạo để khóa mốc `H0`; chỉ A sửa có cờ ở Task 2 sau khi đã lưu golden fixture `H0`. |
| **C** | `team/policy/heattrim_v2_policy.py` | **Tạo mới:** Định nghĩa `HeatTrimH0Policy`, `HeatTrimH1NativeFixPolicy`, `HeatTrimH2PhysicsDispatchPolicy`, `HeatTrimH3FullOptPolicy` (`name` tương ứng `heattrim_h0`..`heattrim_h3`). |
| **C** | `team/policy/heattrim_v2_plant.py` | **Tạo mới:** Module điều phối cấp nhà máy (TOU/CO₂ weights, lưới AHU+VAV + `r*`, `p_exact`, pump estimator, `eod_boiler_cutoff`). |
| **C** | `team/evaluate_heattrim_v2.py` | **Tạo mới:** Đăng ký 4 policy keys vào `POLICY_MAP` và gọi `smart_buildings.evaluate.main()` (không sửa `smart_buildings/`). |
| **C** | `team_tools/build_kaggle_heattrim_v2.py` | **Tạo mới:** Đóng gói bản thắng cuối thành 1 notebook Kaggle tự chứa kèm kiểm tra replay `BIT_EXACT` và metadata `PROVENANCE`. |
| **A** | `team/policy/heattrim_v2_observer.py` | **Tạo mới:** Online observer bù trễ 1 bước + `load` + `mass`, suy đoán phòng trống (`occupancy_release`), `per_ahu_preheat`, `adaptive_margin`, `off_hysteresis`. |
| **A** | `team_tools/hvac_adaptive_readback.py`, `team_tools/hvac_unified_policy.py` | **Sửa có cờ (`default=False`):** Cho phép `H1` bật hạ áp bơm ở `normal`, bật economizer, giữ lag-RLS ở `extreme` + `setback` mà vẫn bảo toàn `H0` bit-exact khi cờ tắt. |
| **A** | `tests/test_heattrim_v2_policy.py`, `tests/fixtures/heattrim_h0_golden.json` | **Tạo mới:** Golden fixture cho `H0`, test hợp đồng kiểu dữ liệu, không sửa `obs`, `reset()` bit-exact và parity khi tắt cờ. |
| **B** | `team_tools/run_heattrim_v2.py` | **Tạo mới:** CLI chạy theo cặp/bậc với ngân sách thời gian (`--timeout-seconds`, `--max-wall-seconds`), lưu `driver.json` & `index.json` trong `artifacts/heattrim_v2/<prefix>/`. |
| **B** | `team_tools/run_batch.py`, `team_tools/assemble_benchmark.py` | **Sửa nhỏ:** Pin thêm `team/evaluate_heattrim_v2.py` và các file `team/policy/heattrim_v2_*.py` vào `numeric_source_pin()` và `PROTECTED`. |
| **B** | `tests/test_heattrim_v2_runner.py` | **Tạo mới:** Unit tests cho source guard, exact roster 5 ca, timeout/budget handling và từ chối dirty working tree. |
| **B** | `team/HEATTRIM_V2_RESULTS.json`, `team/HEATTRIM_V2_RESULTS.md` | **Tạo sau khi chạy xong:** Bảng tổng hợp điểm 4 bậc, phân rã Comfort/Cost/Carbon, kết quả OOD `building_0500`, hashes và giới hạn thực tế. |

---

## 3. Các Bước Thực hiện Chi tiết (Task-by-Task)

### Task 0 — Chốt quyết định nhóm & Khởi tạo nhánh sạch (Cả nhóm — tối đa 30 phút)

- [ ] A, B, C đọc spec này cùng kế hoạch `c8e58b7` trên `main`, thống nhất chọn **1 lộ trình duy nhất** để không phân tán máy chạy.
- [ ] C tạo nhánh phát triển mới từ `main` (`c8e58b7`) và trích đúng 12 module portable của `HeatTrim` từ `fca98ac`:
  ```bash
  git checkout main
  git checkout -b feature/heattrim-v2
  git checkout fca98ac -- \
    team_tools/hvac_zone_response.py \
    team_tools/hvac_thermal_dispatch.py \
    team_tools/hvac_adaptive_policy.py \
    team_tools/hvac_lag_dispatch.py \
    team_tools/hvac_lag_response.py \
    team_tools/hvac_adaptive_readback.py \
    team_tools/hvac_dispatch_kernel.py \
    team_tools/hvac_response_kernel.py \
    team_tools/hvac_readback_fast.py \
    team_tools/hvac_water_reset.py \
    team_tools/hvac_unified_policy.py \
    team_tools/hvac_heat_trim.py
  ```
- [ ] Kiểm tra `git status` đảm bảo không kéo theo bất kỳ file nào trong `artifacts/`.
- [ ] A xuất ngay `tests/fixtures/heattrim_h0_golden.json` (chuỗi 32 bước tổng hợp trên fixture 2 AHU / 4 zone) làm chuẩn đối chiếu bất biến cho `H0` trước khi sửa bất kỳ dòng nào.

### Task 1 — Khóa Mốc `H0` & Dựng Hạ tầng Runner `DEV-SMALL` (C + B làm song song)

- [ ] **C:** Viết khung `team/policy/heattrim_v2_policy.py` đăng ký trước `HeatTrimH0Policy` (`name = "heattrim_h0"`) bọc quanh `HeatTrimPolicy` gốc (bảo đảm `get_action` copy output float32/int32 đúng chuẩn) và tạo `team/evaluate_heattrim_v2.py`.
- [ ] **B:** Cập nhật `numeric_source_pin()` trong `team_tools/run_batch.py`, `PROTECTED` trong `team_tools/assemble_benchmark.py`, viết `team_tools/run_heattrim_v2.py` + `tests/test_heattrim_v2_runner.py`.
- [ ] **Gate kiểm tra nhanh:** Chạy pytest cho runner + smoke 288 bước `heattrim_h0` trên `building_train_1/fairbanks_1`.
- [ ] **B bấm chạy ngay nền `H0` full `DEV-SMALL` (5 ca × 8.640 bước, ~40–45 phút)** trong lúc A và C code `H1`–`H3` ở nhánh làm việc để tận dụng tối đa thời gian máy chạy!

### Task 2 — Phát triển `H1`: Tự sửa 3 lỗi nội tại trên chính `HeatTrim` (A chủ trì, C review)

- [ ] Trong `ReadbackDispatchPolicy` và `UnifiedDispatchPolicy`, thêm các tham số cờ mặc định `False` (để `H0` không đổi) và bật lên trong `HeatTrimH1NativeFixPolicy` (`heattrim_h1`):
  1. `enable_normal_pump_reset=True`: Áp dụng `reset_water_pressure` cho van sưởi ở cả chế độ `normal` thay vì ép cứng `cont[water_pressure_idx] = 1.0` (`20 bar`).
  2. `enable_readback_economizer=True`: Thay dòng gán cứng `cont[ctrl["recirc_idx"]] = 0.4` bằng tính toán tỷ lệ trộn gió ngoài trời khi đang làm mát và `outside < zone_mean - breakeven_k`.
  3. `unify_cold_lag_and_setback=True`: Duy trì bộ ước lượng bù trễ `FastLagResponse` ở khí hậu lạnh kèm bật `setback=True` ngoài giờ khi tòa nhà không có người (`abs(num_occupants) < 0.5`), hạ `comfort_weight` ban đêm để không đốt gas giữ nhiệt dư thừa.
- [ ] Viết unit tests trong `tests/test_heattrim_v2_policy.py`:
  - Khi tắt cả 3 cờ, khớp từng bit với `tests/fixtures/heattrim_h0_golden.json`.
  - Khi bật `H1`: áp suất nước `< 20 bar` ở tải sưởi nhẹ; `recirc < 0.7` khi trời mát mà phòng nóng; `reset()` xóa sạch trạng thái và chạy lại khớp instance mới.
- [ ] Chạy sàng lọc 288 bước `heattrim_h1` trên Fairbanks + Phoenix so với `heattrim_h0`.

### Task 3 — Phát triển `H2` & `H3`: Observer Quán tính Tường, Điều phối Kinh tế–Carbon & Lịch Thông minh (A + C phối hợp)

- [ ] **A (`team/policy/heattrim_v2_observer.py`):**
  - Cài đặt bộ quan sát cân bằng nhiệt trực tuyến bù trễ 1 bước có thành phần tải nhiệt theo chế độ (`load`) và nhiệt dung khối tường (`mass`), kèm giới hạn kẹp an toàn 48 giờ đầu (`cold-start clipping`).
  - Cài đặt các hàm mục tiêu biên nhiệt cho `H3`: `per_ahu_preheat` (tính thời gian đón đầu riêng cho từng nhóm zone thuộc mỗi AHU, dùng cờ `comfort_mode_soon` để tránh bật nhầm ngày nghỉ), `adaptive_margin` (co biên đệm cho phòng nhiễu thấp), `off_hysteresis` và `occupancy_release` (nới biên phòng đã trống).
- [ ] **C (`team/policy/heattrim_v2_plant.py` & `heattrim_v2_policy.py`):**
  - Cài đặt hàm trọng số động theo giờ dựa trên biểu giá điện thương mại TOU (16/18/20 cents/kWh) và hệ số phát thải CO₂ lưới điện theo giờ cùng chi phí/CO₂ khí đốt tự nhiên.
  - Cài đặt bộ giải điều phối đồng thời AHU+VAV cho `H2` (`heattrim_h2`): mở rộng lưới tìm kiếm với các điểm **zero-chiller economizer `r*`**, cộng ước lượng công suất bơm `pump_est`, và **hạ áp suất tĩnh liên tục `p_exact`** xuống mức tối thiểu đủ đáp ứng các phòng đang cần cấp nhiệt/làm mát.
  - Cài đặt `eod_boiler_cutoff` cho `H3` (`heattrim_h3`): ước lượng nhiệt lượng tích trữ trong vòng nước nóng cuối ngày làm việc để hạ lò hơi về `IDLE` sớm khi đủ tải phần ca còn lại; thêm cờ `persistent_shortfall_enabled` (mặc định `False`, kiểm tra riêng qua cổng 288 bước).
- [ ] **Kiểm thử bắt buộc trước khi bàn giao cho B:**
  - `pytest` toàn bộ suite PASS (`test_heattrim_v2_policy.py`, `test_heattrim_v2_runner.py`, regression tests cũ).
  - Đo thời gian suy luận trung vị `< 2 ms/bước`, p95 `< 5 ms/bước`; kiểm tra `reset()` khớp `BIT_EXACT` cho cả `H2` và `H3`.
  - Sàng lọc 288 bước trên Fairbanks + Phoenix: kiểm tra `H3` vs `H3 + persistent_shortfall_enabled` và các cờ con của `H3`; cờ con nào làm tăng tổng loss mà không cải thiện comfort thì tắt trước khi khóa cấu hình chạy full 8.640 bước.

### Task 4 — Chạy Chuỗi Thực nghiệm Chuẩn `DEV-SMALL` + OOD `building_0500` (B chủ trì, C đóng gói Kaggle)

- [ ] Commit sạch toàn bộ mã nguồn số học trên nhánh `feature/heattrim-v2` trước khi chạy full benchmark (đảm bảo `source_guard` pin đúng 1 SHA cho các bậc so sánh).
- [ ] **B chạy tuần tự các lượt full `DEV-SMALL` (5 ca × 8.640 bước, `workers=1`, `threads=1`):**
  1. `heattrim_h0` (nếu đã chạy ở Task 1 và code `H0` không đổi bytes thì kiểm tra khớp hash; nếu đổi SHA chung thì chạy đủ cặp theo quy tắc assembler).
  2. `heattrim_h1` (bằng chứng cải tiến thuần nội tại trên `HeatTrim`).
  3. `heattrim_h3` (ứng viên nộp cuối — chạy trước `H2` theo quy tắc Cut-line để ưu tiên có bản nộp sớm nhất).
  4. `heattrim_h2` (khép kín bậc thang 4 nấc `H0 -> H1 -> H2 -> H3`).
- [ ] **B chạy kiểm chứng OOD trên `generated_dev` (`building_0500`):**
  - Chuẩn bị kịch bản portable qua `python -m team_tools.prepare_scenarios --output artifacts/portable-generated-htv2 --scenario building_0500/atlanta_4` (và `building_0500/fairbanks_3` nếu còn ngân sách).
  - Chạy đối chứng `heattrim_h0` vs `heattrim_h3` đủ 8.640 bước trên `building_0500` để chứng minh Online Adaptation tổng quát hóa sang tòa nhà chưa từng thấy (đối lập với thất bại 111/120 phòng của `B04 Ridge`).
- [ ] **C đóng gói & kiểm chứng bài nộp Kaggle duy nhất:**
  - Chạy `python -m team_tools.build_kaggle_heattrim_v2` xuất notebook tự chứa cho bậc đạt mean loss `DEV-SMALL` thấp nhất (kỳ vọng `heattrim_h3 < 0.01133`).
  - Chạy bài test replay trên chuỗi 576 observation thật xác nhận đầu ra notebook nhúng khớp `BIT_EXACT` với class Python trong repo.
  - Nộp lên Kaggle (khi được nhóm/user xác nhận nộp), lưu lại `scriptVersionId`, SHA256 notebook và ảnh/log điểm Public thật.

### Task 5 — Tổng hợp Bằng chứng, Khóa Kỹ thuật (trước 20:00 ngày 11/12) & Học lại cho Vấn đáp (12–14/12)

- [ ] **B** tổng hợp `team/HEATTRIM_V2_RESULTS.json` và `team/HEATTRIM_V2_RESULTS.md`, bao gồm:
  - Bảng điểm 5 kịch bản + mean loss + worst-case loss + phân rã `comfort_loss` / `energy_loss` / `carbon_loss` của `pid_water`, `member_a`, `H0`, `H1`, `H2`, `H3` và mốc tham chiếu `R01`.
  - Kết quả OOD trên `building_0500`.
  - 3 biểu đồ phục vụ trực tiếp báo cáo ML:
    1. Biểu đồ cột chồng tiến hóa Loss (`pid_water -> member_a -> H0 -> H1 -> H2 -> H3`) tách 3 màu Comfort / Cost / Carbon.
    2. Biểu đồ đường hành vi đầu ca sáng và cuối ca chiều tại Fairbanks (so sánh nhiệt độ phòng, trạng thái AHU và nhiệt độ nước lò hơi khi có `per_ahu_preheat` + `eod_boiler_cutoff`).
    3. Biểu đồ đối chiếu OOD Generalization trên `building_0500` (`B04 Offline Ridge` vs `HeatTrimV2 Online Adaptation`).
- [ ] Kiểm tra `git status` và `git diff --cached`: tuyệt đối không commit dữ liệu mô phỏng, CSV lớn, model binary hay đường dẫn tuyệt đối của máy cá nhân.

---

## 4. Lịch Chạy Nước Rút theo Giờ (10/12 – 14/12/2026)

| Khung giờ | Thành viên A | Thành viên B | Thành viên C (Dũng) | Cổng kiểm soát (Gate) |
| :--- | :--- | :--- | :--- | :--- |
| **10/12, 12:30–14:00** | Xuất golden fixture `H0`; bắt đầu code `H1`. | Sửa guards `run_batch` / `assemble_benchmark`, viết `run_heattrim_v2.py`. | Khởi tạo nhánh `feature/heattrim-v2`, trích 12 file `H0`, dựng `heattrim_v2_policy.py`. | **Gate 0:** Nhóm chốt kế hoạch; smoke `H0` chạy thông. |
| **10/12, 14:00–18:30** | Hoàn tất `H1` + `heattrim_v2_observer.py` (`H2`/`H3`) + unit tests. | Chạy full `DEV-SMALL` cho `H0` (~45p); chuẩn bị kịch bản portable `building_0500`. | Hoàn tất `heattrim_v2_plant.py` (`H2`/`H3`) + builder notebook Kaggle. | **Gate 1:** Toàn bộ pytest PASS; smoke 288 bước `H1/H2/H3` đạt. |
| **10/12, 19:30–23:30** | Phân tích nhanh log smoke Fairbanks/Phoenix để chốt bật/tắt các cờ con của `H3`. | Chạy full `DEV-SMALL` cho `H1` và `H3` (~1.5 giờ tổng). | Đóng gói notebook `H3` kiểm `BIT_EXACT`; nộp thử Kaggle lượt 1 (nếu `H3` vượt mốc local). | **Gate 2:** Có số đo full 5 ca đầu tiên của `H0`, `H1`, `H3`. |
| **11/12, 08:00–13:00** | Tinh chỉnh tối đa 1 vòng nhỏ nếu phát hiện cờ con gây regression ở 1 khí hậu. | Chạy full `DEV-SMALL` cho `H2` (khép đủ 4 bậc) + chạy OOD `building_0500`. | Cập nhật bản đóng gói cuối cùng (nếu có vòng chỉnh sáng 11/12) và chốt bài nộp Kaggle. | **Gate 3 (Feature Freeze 13:00):** Cấm sửa thuật toán sau 13:00. |
| **11/12, 14:00–20:00** | Viết mục Phương pháp tầng Phòng & Online Observer; review chéo số liệu của B. | Xuất `HEATTRIM_V2_RESULTS.json/md` + vẽ 3 biểu đồ chuẩn; chạy test trên môi trường sạch. | Viết mục Điều phối Kinh tế–Carbon, Tích hợp & Minh bạch Nguồn gốc (`PROVENANCE`). | **Gate 4 (Technical Freeze 20:00):** Khóa toàn bộ code & bằng chứng. |
| **12/12 – 14/12** | Nắm chắc công thức PI, `H1`, lag observer, `adaptive_margin`, `per_ahu_preheat`. | Nắm chắc B01–B04, lý thuyết OOD/Domain Shift, quy trình Ablation & ý nghĩa từng biểu đồ. | Nắm chắc toàn bộ luồng điều phối TOU/CO₂, `r*`, `p_exact`, `eod_boiler_cutoff` & Kaggle pipeline. | Hoàn thiện báo cáo nộp trước **23:30 ngày 14/12** & diễn tập vấn đáp. |

---

## 5. Khung Kịch bản Báo cáo & Vấn đáp 12–15 phút (Dành cho ngày 12–14/12)

1. **Mở đầu & Bài toán (C — 2 phút):** Giới thiệu bài toán điều khiển HVAC đa tòa nhà/đa khí hậu (60% Comfort – 20% Cost – 20% Carbon), thách thức chiều dữ liệu thay đổi động và cảm biến trễ pha, cùng kiến trúc 1 hệ thống thống nhất của nhóm.
2. **Hạ tầng Dữ liệu & Lý do chuyển từ Offline ML sang Online Adaptation (B — 3.5 phút):** Trình bày B01–B04 (kiểm toán 807 trường, phát hiện trễ pha VAV, bộ đo chuẩn `DEV-SMALL` & khóa `frozen_holdout`, kết quả `B04 Ridge` thất bại trên 111/120 phòng của tòa nhà lạ `building_0500` do Domain Shift và dữ liệu vòng kín).
3. **Tiến hóa Tầng Phòng, Vá lỗi Nội tại `H1` & Online Observer (A — 3.5 phút):** Trình bày hành trình tự xây từ `member_a` lên `HeatTrim` (`H0`), cách nhóm phát hiện và tự vá 3 lỗi vật lý nội tại trong `H1`, sau đó nâng cấp lên bộ quan sát cân bằng nhiệt bù trễ có quán tính tường và `per_ahu_preheat` / `adaptive_margin`.
4. **Điều phối Kinh tế–Carbon (`H2`–`H3`), Bảng Ablation 4 Bậc & Kết quả Xếp hạng (C — 4 phút):** Chiếu phân rã loss chứng minh >98% dư địa tối ưu nằm ở Cost + Carbon; giải thích hàm mục tiêu TOU + CO₂ theo giờ, `zero-chiller economizer r*`, hạ áp liên tục `p_exact` và cắt lò hơi cuối ca `eod_boiler_cutoff`; trình bày bảng kết quả 4 bậc `H0 -> H1 -> H2 -> H3` + OOD `building_0500` + điểm xếp hạng Kaggle và ma trận minh bạch nguồn gốc Apache-2.0.
