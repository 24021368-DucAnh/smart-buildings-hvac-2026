# A/B — Cost proxy, reward thật và giới hạn đòn bẩy

Ngày11/12/2026. Phân tích **offline trên R04 đã audit**, không chạy controller/benchmark mới, không sửa R08 đang full Kaggle. Dùng năm ca R04 trong ZIP R07 đã VERIFIED; đây không phải kết quả R08 hoặc dự báo điểm0.00938.

## Kết luận để chọn hướng phát triển

1. Hệ số điện/gas1.9 của nmindui là một xấp xỉ có cơ sở, chưa phải lỗi lớn đã được chứng minh. Tỷ số marginal loss theo reward thật thay đổi khoảng **1.81335–2.34598** ở năm ca. Không có căn cứ chỉ thay1.9 bằng một số khác rồi gọi là tối ưu mới.
2. Trên **mean loss năm ca DEV**, phần cost+carbon quy cho gas chiếm **77.6234%**, electricity **20.9670%**, comfort khoảng **1.4096%**. Đây là tỷ trọng **weighted normalized loss**, không phải phần trăm kWh hoặc tiền.
3. Một thay đổi chỉ tận dụng safety slack3% của pump có đòn bẩy hạn chế. Dưới giả định giữ nguyên gas/comfort/flow và coi toàn điện là pump một cách rất lạc quan, upper bound của mean DEV improvement chỉ khoảng **0.61069%**. Bound này **không áp cho R08**, vì R08 đổi water target và có thể đổi gas/comfort/trajectory.
4. Các số trên dùng để ưu tiên cơ chế; không chuyển thành dự báo leaderboard. Kết quả full R04/R08 vẫn là bước quyết định tiếp theo, không thêm candidate khác trong lúc chờ.

![Fuel loss budget and marginal ratio](reward_proxy_evidence_20261211/fuel_budget_and_proxy.png)

## A — Từ đơn vị vật lý đến objective

Với một bước300s, gọi `c_e,c_g` là cost của1W trong bước, `b_e,b_g` là carbon của1W; `Emax,Gmax` là normalization scales từ config, không là giới hạn công suất vật lý. Gọi `w_p,w_c,w_b` là trọng số comfort/cost/carbon, `W=sum(weights)`:

```text
Dcost = c_e * Emax + c_g * Gmax
Dcarbon = b_e * Emax + b_g * Gmax
a_e = [w_c*c_e/Dcost + w_b*b_e/Dcarbon] / W
a_g = [w_c*c_g/Dcost + w_b*b_g/Dcarbon] / W
Lfuel(t) = a_e(t)*P_e(t) + a_g(t)*P_g(t)
rho(t) = a_e(t)/a_g(t)
```

Trong source, cost/carbon là tuyến tính theo mức tiêu thụ không âm và không bị clip tại max normalization. Vì vậy đạo hàm marginal này là chính xác cho **thành phần nhiên liệu tại timestamp đang xét**, với tariff/default model đã pin. Nó không tính phản ứng comfort/future thermal load khi đổi action.

Coil requested watts trong dispatcher không bằng gas burner watts tức thời: còn energy storage của bồn, heat losses và động học. Tương tự, electricity gồm fan, cooling và pump; CSV money không có meter riêng để quy toàn bộ thay đổi điện cho pump. Đây là lý do không biến một phép đổi hệ số proxy thành cam kết tiết kiệm toàn episode.

### Đọc đúng timestamp

`SimulationTracker` lấy timestamp sau `env.step`, rồi lấy reward info. `SimulatorFlexibleGeometries.reward_info` dùng chính current timestamp làm **start** và cộng300s làm end. Công cụ dùng đúng timestamp CSV qua conversion protobuf→UTC của official code, **không trừ300s**. Đây là mô tả source hiện tại, không sửa reward/evaluator. Test ở06:00 vàtimezone offset kiểm trực tiếp với reward object chính thức; rawcarbon/normalizedcomponents tiếp tục được đối chiếu để bắt lệch lịch.

## B — Phân rã dữ liệu thật, nguồn và kiểm chứng

Từ cost quan sát, suy aggregate fuel power theo default frozen tariff (`P_e=cost_e/c_e`, tương tự gas), rồi tái dựng carbon và normalized cost/carbon để so với CSV. Không dùng GIN làm feature inference: config chỉ được đọc offline, yêu cầu LF SHA khớp receipt gốc; custom tariff override bị từ chối. ZIP/receipt/summary/CSV/model sources cũng phải khớp hash của audit.

| Ca | Marginal ratio min / median / max | Electrical loss | Gas loss |
|---|---|---:|---:|
| Fairbanks | 1.81335 / 1.84844 / 2.10165 | 0.0014183920 | 0.0402152008 |
| Denver | 1.81702 / 1.94455 / 2.20871 | 0.0003981332 | 0.0031859160 |
| Phoenix | 1.81702 / 1.92490 / 2.20871 | 0.0006804576 | 0.0005106392 |
| Atlanta | 2.02390 / 2.08148 / 2.34598 | 0.0040125602 | 0.0000075137 |
| Singapore | 2.00072 / 2.06247 / 2.31819 | 0.0053552715 | 0.0000062844 |

Median là median trên8640 timestamps, không trọng số theo công suất/loss. Aggregate loss được cộng theo fuel qua các hàng rồi lấy mean năm ca; không lấy trung bình phần trăm của từng ca. Residual lớn nhất giữa tổng fuel loss tái dựng và cost+carbon audit khoảng **2.79e-11** mỗi bước, phù hợp precision serialization.

Mean baseline0.011317605897921718, trong đó electrical0.0023729629087691903 và gas0.008785110825727764. Tại cùng điều kiện cost model, một **minh họa giảm1.470588% DEV loss** sẽ cần giảm phần electrical loss khoảng7.0138%, hoặc gas loss khoảng1.8945%, nếu các phần còn lại giữ nguyên. Không khẳng định đây là action khả thi hoặc tỷ lệ sẽ chuyển sang Kaggle; dùng cùng tỷ lệ chỉ để so đòn bẩy với mục tiêu hiển thị0.00952→0.00938.

### Bound cho pump slack, không phải bound R08

R04 tính pressure≈1.03*max(want)^2. Nếu một candidate chỉ bỏ safety slack bằng cách mở tất cả valve để giữ đúng flow và giữ mọi thermal channel/trajectory, pressure giảm tối đa `1−1/1.03≈2.9126%` ở trường hợp chưa clip. Với model pump `Ppump=flow*density*gravity*head/efficiency`, công suất giảm cùng tỷ lệ nếu flow/efficiency không đổi.

```text
max_relative_total_DEV_gain
    <= (1 - 1/1.03) * (electrical_loss / total_loss)
    ≈ 0.00610689 = 0.610689%
```

Bound còn giả định phi thực tế rằng **toàn electricity là pump**; fan/cooling thật làm phần pump nhỏ hơn. Trường hợp valve đã mở hết/pressure clip có thể không có slack. Nếu đổi water target, delivered heat, gas hoặc comfort thì giả định không còn đúng và không được dùng bound này. Do đó không kết luận R08 không thể cải thiện từ bound cho một cơ chế khác.

## Đóng góp và bước tiếp

- A: chỉ rõ công thức/đơn vị, same-state proof khác trajectory guarantee, giới hạn capacity và physical-energy accounting. Đây là cơ sở loại hướng có đòn bẩy quá nhỏ, không phải một controller mới.
- B: công cụ [analyse_reward_proxy.py](../../team_tools/analyse_reward_proxy.py), [tests](../../tests/test_analyse_reward_proxy.py), model/receipt/hash reconciliation và [evidence JSON/CSV](reward_proxy_evidence_20261211/PROXY_ALIGNMENT.json). Đã chạy30tests, gồm đối chiếu reward chính thức, timezone/holiday/hour boundary và tamper/freshness/privacy. Không chạy simulator.
- C: [CURRENT_STATUS](../CURRENT_STATUS.md) gom một chỗ baseline/candidate/source/notebook/việc cần làm. Không tạo bản nộp mới vì M18 không đổi.

Code/phân tích/tests có Codex hỗ trợ; không tự quy giờ công hoặc tác giả cá nhân A/B/C. No holdout, no tuning theo city hoặc dùng dữ liệu tương lai tại inference. Chỉ xét tích hợp sau full evidence/gates và điểm nộp thật; goal0.00938 chưa đạt.
