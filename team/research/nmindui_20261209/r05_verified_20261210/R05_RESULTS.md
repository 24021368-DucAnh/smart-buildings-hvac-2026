# R05 DEV-SMALL — Kết quả đối chứng với R04

## Tóm tắt

**VERIFIED · KEEP_R04**. Giữ R04 theo các ngưỡng xét duyệt trong bảng bên dưới. Audit bao gồm 5 ca cố định, mỗi ca chạy cả R04 và R05 trong 8,640 bước.

Mean loss R04 **0.011317605897921718**, R05 **0.011318219267071088**, Δ **+6.13369149370796e-07**. Mức giảm tương đối là **-0.005419601592%**. Loss thấp hơn tốt hơn.

Weighted comfort loss tăng ở **2/5 ca**. Cộng 5 ca, chênh lệch chi phí khí đốt tự nhiên ghi bởi simulator là **+2.1623323084713775**. R05 ghi nhận **1948** quyết định đổi phương án thắng.

Phạm vi kết luận là bộ phát triển DEV-SMALL. Điểm leaderboard và quyết định phát hành của nhóm cần bằng chứng riêng.

## Loss và các thành phần có trọng số

Δ luôn bằng R05 trừ R04. Mean là trung bình đều 5 ca. Loss và các thành phần bên dưới tính trên mỗi bước.

| Kịch bản | Loss R04 | Loss R05 | Δ loss | Δ comfort | Δ cost | Δ carbon |
| --- | --- | --- | --- | --- | --- | --- |
| `building_train_1/fairbanks_1` | 0.042348683991637395 | 0.04235279491241541 | +4.110920778017946e-06 | -3.4795048946484244e-05 | +1.6230162306816315e-05 | +2.2675810381504735e-05 |
| `building_train_2/denver_8` | 0.0036570099643347055 | 0.003657498989779621 | +4.890254449154904e-07 | -4.6989391685138744e-07 | +5.34154689241402e-07 | +4.24769873293325e-07 |
| `building_train_4/phoenix_8` | 0.0011926619459696095 | 0.0011923431676151537 | -3.187783544557777e-07 | +2.1273856513441028e-08 | -5.3798896799484366e-08 | -2.862538692878459e-07 |
| `building_train_5/atlanta_6` | 0.004022550132179379 | 0.0040213285876188505 | -1.2215445605286493e-06 | -4.174976803186545e-08 | -4.93804176652634e-07 | -6.859931953065402e-07 |
| `building_train_7/singapore_6` | 0.005367123455487499 | 0.005367130677926403 | +7.22243890388663e-09 | +1.6416480422013017e-10 | +5.7826939703700675e-09 | +1.2845891804707382e-09 |

![Chênh lệch loss R05 trừ R04 theo từng ca. Thanh âm là loss thấp hơn.](loss_delta.png)

![Chênh lệch weighted comfort, cost và carbon loss. Mỗi ô có trục riêng.](component_delta.png)

## Chi phí năng lượng và carbon trong simulator

Chi phí dùng đơn vị tiền tệ trong reward. Carbon dùng đơn vị ghi bởi simulator. Dòng tổng cộng gộp đúng năm lượt đối chứng.

| Kịch bản | Δ Electricity cost | Δ Natural gas cost | Δ Total energy cost | Δ Carbon emitted |
| --- | --- | --- | --- | --- |
| `building_train_1/fairbanks_1` | +2.5916120428591967 | +2.231210910482332 | +4.822822953341529 | +14.521646521054208 |
| `building_train_2/denver_8` | +0.26496550627052784 | +0.07822827394556953 | +0.34319378021609737 | +0.6223407741636038 |
| `building_train_4/phoenix_8` | +0.01726576592773199 | -0.04316800594097003 | -0.025902240013238043 | -0.27798349782824516 |
| `building_train_5/atlanta_6` | -0.16025640070438385 | -0.10393887001555413 | -0.264195270719938 | -0.8744387477636337 |
| `building_train_7/singapore_6` | +0.0015101432800292969 | 0 | +0.0015101432800292969 | +0.0008202418684959412 |
| **Tổng 5 ca** | +2.715097057633102 | +2.1623323084713775 | +4.877429366104479 | +13.992385291494429 |

## Ngưỡng xét duyệt

| Ngưỡng | Mức ghi nhận | Kết quả |
| --- | --- | --- |
| Mean loss giảm ≥ 0.1% | -0.005419601592% | Không đạt |
| Δ loss mỗi ca ≤ 1e-7 | +4.110920778017946e-06 | Không đạt |
| Δ weighted comfort loss mỗi ca ≤ 1e-6 | +2.1273856513441028e-08 | Đạt |
| Có trim áp suất | 10191 | Đạt |
| Có đổi xếp hạng R05 | 1948 | Đạt |
| Nguồn và đầu vào đã audit | 10 lượt | Đạt |

## Chẩn đoán và thời gian chạy

Modeled fan Wh là ước tính chênh lệch trước và sau trim ngay trong từng policy, trước giới hạn AHU. Chỉ số điện ghi bởi simulator trong bảng trên là chi phí.

| Kịch bản | Trim R04/R05 | Đổi hạng R05 | Modeled fan Wh R04/R05 | Wall giây R04/R05 | CPU giây R04/R05 |
| --- | --- | --- | --- | --- | --- |
| `building_train_1/fairbanks_1` | 2952 / 3699 | 827 | 88849.64773336053 / 150873.86252239347 | 647.399 / 688.127 | 646.7108829260001 / 687.485318977 |
| `building_train_2/denver_8` | 948 / 1385 | 442 | 11638.355346718337 / 23037.343244979857 | 1234.709 / 1223.628 | 1233.8476585189999 / 1222.7958697870001 |
| `building_train_4/phoenix_8` | 212 / 617 | 420 | 2050.250487273792 / 11193.598632144392 | 900.576 / 894.688 | 899.888357049 / 893.937328324 |
| `building_train_5/atlanta_6` | 58 / 304 | 255 | 776.6148328868439 / 7711.483399702935 | 945.043 / 971.792 | 944.2502952479999 / 971.036262124 |
| `building_train_7/singapore_6` | 6 / 10 | 4 | 103.39322278072359 / 236.20563216443406 | 447.54 / 452.069 | 446.985440339 / 451.54952719799996 |

Wall time driver **8427.648720194 s**, notebook kể cả setup **8484.827703681 s**. Giờ công chưa có số liệu.

## Bằng chứng

Snapshot chạy `e95cec8f1271269cc111031d24ec666243bc9473` từ source `e38b916721a05c2c69804b0f41968fd194171ce5`. [Số đầy đủ, thành phần, diagnostics và các hash đã đối chiếu](R05_RESULTS.json).

[SHA-256 của audit đầu vào và các tệp xuất](export_manifest.json).
