# R06 DEV-SMALL — Kết quả đối chứng với R04

## Tóm tắt

**VERIFIED · KEEP_R04**. Giữ R04 theo các ngưỡng xét duyệt trong bảng bên dưới. Audit bao gồm 5 ca cố định, mỗi ca chạy cả R04 và R06 trong 8,640 bước.

Mean loss R04 **0.011317605413919627**, R06 **0.011317605413919627**, Δ **0**. Mức giảm tương đối là **0.000000000000%**. Loss thấp hơn tốt hơn.

Weighted comfort loss tăng ở **0/5 ca**. Cộng 5 ca, chênh lệch chi phí khí đốt tự nhiên ghi bởi simulator là **0**. R06 ghi nhận **0** quyết định đổi phương án thắng.

Phạm vi kết luận là bộ phát triển DEV-SMALL. Điểm leaderboard và quyết định phát hành của nhóm cần bằng chứng riêng.

## Loss và các thành phần có trọng số

Δ luôn bằng R06 trừ R04. Mean là trung bình đều 5 ca. Loss và các thành phần bên dưới tính trên mỗi bước.

| Kịch bản | Loss R04 | Loss R06 | Δ loss | Δ comfort | Δ cost | Δ carbon |
| --- | --- | --- | --- | --- | --- | --- |
| `building_train_1/fairbanks_1` | 0.042348683991637395 | 0.042348683991637395 | 0 | 0 | 0 | 0 |
| `building_train_2/denver_8` | 0.003657007544324255 | 0.003657007544324255 | 0 | 0 | 0 | 0 |
| `building_train_4/phoenix_8` | 0.0011926619459696095 | 0.0011926619459696095 | 0 | 0 | 0 | 0 |
| `building_train_5/atlanta_6` | 0.004022550132179379 | 0.004022550132179379 | 0 | 0 | 0 | 0 |
| `building_train_7/singapore_6` | 0.005367123455487499 | 0.005367123455487499 | 0 | 0 | 0 | 0 |

![Chênh lệch loss R06 trừ R04 theo từng ca. Thanh âm là loss thấp hơn.](loss_delta.png)

![Chênh lệch weighted comfort, cost và carbon loss. Mỗi ô có trục riêng.](component_delta.png)

## Chi phí năng lượng và carbon trong simulator

Chi phí dùng đơn vị tiền tệ trong reward. Carbon dùng đơn vị ghi bởi simulator. Dòng tổng cộng gộp đúng năm lượt đối chứng.

| Kịch bản | Δ Electricity cost | Δ Natural gas cost | Δ Total energy cost | Δ Carbon emitted |
| --- | --- | --- | --- | --- |
| `building_train_1/fairbanks_1` | 0 | 0 | 0 | 0 |
| `building_train_2/denver_8` | 0 | 0 | 0 | 0 |
| `building_train_4/phoenix_8` | 0 | 0 | 0 | 0 |
| `building_train_5/atlanta_6` | 0 | 0 | 0 | 0 |
| `building_train_7/singapore_6` | 0 | 0 | 0 | 0 |
| **Tổng 5 ca** | 0 | 0 | 0 | 0 |

## Ngưỡng xét duyệt

| Ngưỡng | Mức ghi nhận | Kết quả |
| --- | --- | --- |
| Mean loss giảm ≥ 0.1% | 0.000000000000% | Không đạt |
| Δ loss mỗi ca ≤ 1e-7 | 0 | Đạt |
| Δ weighted comfort loss mỗi ca ≤ 1e-6 | 0 | Đạt |
| Có trim áp suất | 8352 | Đạt |
| Có đổi xếp hạng R06 | 0 | Không đạt |
| Nguồn và đầu vào đã audit | 10 lượt | Đạt |

## Chẩn đoán và thời gian chạy

Modeled fan Wh là ước tính chênh lệch trước và sau trim ngay trong từng policy, trước giới hạn AHU. Chỉ số điện ghi bởi simulator trong bảng trên là chi phí.

| Kịch bản | Trim R04/R06 | Đổi hạng R06 | Modeled fan Wh R04/R06 | Wall giây R04/R06 | CPU giây R04/R06 |
| --- | --- | --- | --- | --- | --- |
| `building_train_1/fairbanks_1` | 2952 / 2952 | 0 | 88849.64773336053 / 88849.64773336053 | 798.54 / 797.437 | 796.2077003210001 / 793.701156054 |
| `building_train_2/denver_8` | 948 / 948 | 0 | 11638.40738477523 / 11638.40738477523 | 1470.367 / 1466.618 | 1466.241183876 / 1462.7421281329998 |
| `building_train_4/phoenix_8` | 212 / 212 | 0 | 2050.250487273792 / 2050.250487273792 | 1061.232 / 1086.499 | 1058.341208961 / 1083.834666261 |
| `building_train_5/atlanta_6` | 58 / 58 | 0 | 776.6148328868439 / 776.6148328868439 | 1117.517 / 1126.718 | 1114.708698499 / 1123.848769519 |
| `building_train_7/singapore_6` | 6 / 6 | 0 | 103.39322278072359 / 103.39322278072359 | 541.51 / 544.822 | 540.069691453 / 543.415927318 |

Wall time driver **10038.289919265 s**, notebook kể cả setup **10112.239867731 s**. Giờ công chưa có số liệu.

## Bằng chứng

Snapshot chạy `4ccc84418870e41a5487ef7db84c0288e961083e` từ source `c5cdc333293d818c97002638b5f985ee52b4ca1f`. [Số đầy đủ, thành phần, diagnostics và các hash đã đối chiếu](R06_RESULTS.json).

[SHA-256 của audit đầu vào và các tệp xuất](export_manifest.json).


## Bộ lọc thành phần R06

**component_guard**: đã đối chiếu counters và max increase với audit; đây là quan hệ proxy ở cùng trạng thái, không là bảo đảm return hoặc safety.

| Kịch bản | Lần xếp hạng | Nhận row mới | Đề xuất R05 đổi row | Đề xuất bị loại | Giữ OFF |
| --- | --- | --- | --- | --- | --- |
| `building_train_1/fairbanks_1` | 14760 | 0 | 834 | 834 | 0 |
| `building_train_2/denver_8` | 28365 | 0 | 446 | 446 | 17 |
| `building_train_4/phoenix_8` | 19552 | 0 | 414 | 414 | 10 |
| `building_train_5/atlanta_6` | 26110 | 0 | 255 | 255 | 0 |
| `building_train_7/singapore_6` | 13068 | 0 | 4 | 4 | 0 |

Cột đề xuất R05 được tính tại trạng thái mà R06 đi qua, không phải replay quỹ đạo của lượt R05 cũ. Số nhận và số loại không tạo một partition: có thể loại winner không ràng buộc rồi nhận một row hợp lệ khác.

Tỷ lệ nhận trên tổng lần xếp hạng: 0.0. Nếu không có lần xếp hạng thì tỷ lệ để null. Full không đổi row là no-op, giữ R04.

Bốn max increase được giữ trong JSON/CSV; không được dùng tolerance dương để gọi component_guard đạt. Các counter là diagnostics của controller, không thay phép đo meter.

Report kiểm tính nhất quán audit.json. Raw ZIP/source/input provenance phải được auditor xác minh trước. Đây là development set đã dùng thiết kế, chưa là holdout độc lập.
