# Fairbanks 2.016 bước: chẩn đoán R06 và chọn hướng R07

11/12/2026. User chạy; Codex đọc export và tính lại bằng stdlib, không chạy thêm simulator/controller/test. R04 giữ baseline. R07 dưới đây là hướng được chọn để phát triển, chưa implementation hoặc có gain.

## Kết quả đã kiểm

Receipt/ZIP/source-input hashes đã đối chiếu. Đủ 2.016 exact action checks với R04, mismatch/error bằng 0, thời gian wall 94,75 giây. Đây là xác nhận cho trajectory này, không phải bảo đảm mọi episode. Unit suite sau sửa fixture chưa được user báo.

| Chỉ số | Kết quả |
| --- | ---: |
| AHU dispatch không vào grid | 5.160 |
| Lượt xếp hạng | 2.904 |
| Unrestricted winner khác R04 | 156 |
| R06 chấp nhận | 0 |
| Grid row giảm strict proxy | 4.490 |
| Grid row vừa giảm strict vừa qua guard | 0 |
| Samples lưu / bị bỏ do cap | 156 / 0 |

156 mẫu là decision của AHU tại 126 timestep khác nhau. Các row top-K có thể tương đương theo mô hình trong cùng bước, không phải các thử nghiệm độc lập.

## R06 chặn điều gì?

148 đề xuất vi phạm fan + coil từng zone; 8 đề xuất vi phạm thêm miss từng zone. Đếm overlap không được cộng như các sự kiện độc lập. Cả 4.490 strict-improving row đều bị chặn bởi fan và ít nhất một zone coil, 230 row vi phạm thêm zone miss (theo counters toàn lượt).

Tính lại riêng 156 unrestricted winner đã lưu cho thấy **fan tăng, tổng coil tăng, chiller không đổi và tổng miss giảm ở cả 156**. Do đó proxy giảm là do đánh đổi năng lượng lấy việc phục hồi target-band miss, không phải tiết kiệm năng lượng:

```text
delta_proxy = 1.9 * (delta_fan + delta_chiller)
              + delta_sum_coil + 30000 * delta_sum_miss
```

Fan tăng trung vị 50,164 proxy units; tổng coil tăng trung vị 485,168; delta proxy trung vị −364,627. Đây không phải tiền/kWh/official loss. `miss` tính theo target band của controller; không đồng nhất với occupied comfort regret chính thức.

Mức trọng số comfort hòa vốn tính hậu nghiệm từ các cặp này nằm khoảng 8.566,96–29.609,77, trung vị 19.389,80. Không dùng trung vị đó như một hệ số R07 đã được xác nhận; chưa có cơ sở chọn tuning tối ưu hoặc kết luận toàn bộ objective 30.000 là sai.

## Pump và các hướng bị loại

- 61/156 đề xuất làm global pump command theo công thức tăng; 3 đề xuất tạo threshold crossing mới trên 9. Đây là counterfactual cùng state, thay một AHU và giữ các AHU khác tại R04; không phải actual boost execution hoặc energy đo được.
- Nếu chỉ giữ chiller/miss từng zone không tăng và global pump không tăng, còn 89/156 winner. Nhưng cả 89 vẫn tăng fan và tổng coil, nên chưa có cơ sở coi đây là bản sửa đủ cho R05. Trong 89, 12 có pressure bị clip ở 20; 77 dưới 20. Không gọi toàn bộ 89 là slack do AHU khác.
- Hạ fan pressure dưới 200 Pa không được chọn: public `AirHandler.supply_air_static_pressure_setpoint` trả về max(command, min pressure), mặc định min là 200. Trim dưới sàn mà mở damper để bù có thể làm lưu lượng thực tăng; không giữ được hợp đồng R04.
- Thử nhiều hệ số comfort trong hôm nay bị loại vì thiếu trace các row ngoài top-K, nguy cơ fit một climate và cần thêm nhiều full runs.

## Hướng R07 được chọn: giảm boost nước nóng theo nhu cầu coil

43/156 mẫu có water ≥347 K trong khi global R04 pump pressure ≤9; tương ứng 40 timestep khác nhau trong tập mẫu được lưu. Đây là dấu hiệu có thể nghiên cứu headroom nhiệt, **chưa chứng minh R04 đang boost thừa**. Không đại diện tần suất của toàn bộ 2.016 bước và không biết future heating load.

Controller hiện tại đặt `boost_until = k + 36` khi pressure >9, rồi giữ target 350 K trong cửa sổ đó nếu loop đang active. Boiler có động học, năng lượng bồn, trao đổi nhiệt và nhiệt thất thoát. Giả thuyết R07: dùng nhu cầu coil toàn building để giảm phần nhiệt độ boost không cần cho nhu cầu hiện tại, thay vì trả thêm fan/coil để giảm miss trong bộ xếp hạng.

Chọn **một thay đổi duy nhất ở water setpoint**: giữ nguyên R04 grid/ranking/trim/occupancy và các lệnh AHU/VAV/pump ở cùng observation; thu các plan R04 để tính nhiệt độ nước cần thiết. R07 không mang selector R05/R06 vào đường action.

[Thiết kế cụ thể và giới hạn](../../docs/superpowers/specs/2026-12-11-r07-hot-water-reset-design.md).

## Lộ trình chốt notebook hôm nay

1. Triển khai riêng R07 demand-based hot-water reset và unit contracts, giữ flag-off identity với R04. Chưa thử nhiều hệ số hoặc mở thêm hướng.
2. User chạy unit, smoke để xác nhận activation/feasibility/không lỗi. Smoke không quyết định gain.
3. Nếu còn đủ thời gian và smoke hợp lệ, đóng gói một đối chứng đầy đủ R04/R07 trên roster cũ, 8.640 bước/arm, cùng gates; user chạy Kaggle. Không tự nới gate khi xem kết quả.
4. Notebook chốt là R07 chỉ khi có full evidence đủ điều kiện review và team chọn release; nếu chưa đủ hoặc regression thì chốt notebook R04. R07 có thể giữ như experiment riêng nhưng không gọi là cải tiến đã chứng minh.

Không cần chạy thêm shadow Fairbanks hoặc năm ca shadow trước khi phát triển candidate này. Raw export giữ local; [bằng chứng portable](../research/nmindui_20261209/R06_SHADOW_DIAGNOSIS_20261211.json). Codex hỗ trợ phân tích/thiết kế; không suy human authorship/hours hoặc novelty quốc tế từ mốc này.
