# R05 — kết quả đối chứng đã audit: giữ R04

**VERIFIED · KEEP_R04**, đủ 5 cặp × 2 policy × 8640 bước, errors rỗng.
User chạy Kaggle CPU; Codex audit/export từ kết quả đã có, không chạy benchmark
mới. Run `r05-430fae956f99`, source `e38b916721a05c2c69804b0f41968fd194171ce5`,
snapshot `e95cec8f1271269cc111031d24ec666243bc9473`.

Mean loss R04 **0.011317605897921718**, R05 **0.011318219267071088**;
delta **+6.13369149370796e-7**, tức loss tăng **0.0054196016%**.
Không đạt gain yêu cầu ≥0.1%; Fairbanks và Denver vượt gate delta≤1e-7.
Comfort/provenance/trim/rank-activation gates đạt. Không nâng R05 thành default.

| Ca | Loss R04 | Loss R05 | Delta R05−R04 | Loss tương đối | Kết luận |
| --- | ---: | ---: | ---: | ---: | --- |
| building_train_1/fairbanks_1 | 0.0423486839916 | 0.0423527949124 | +4.11092077802e-06 | +0.00970732% | Xấu hơn, vượt gate |
| building_train_2/denver_8 | 0.00365700996433 | 0.00365749898978 | +4.89025444915e-07 | +0.01337228% | Xấu hơn, vượt gate |
| building_train_4/phoenix_8 | 0.00119266194597 | 0.00119234316762 | -3.18778354456e-07 | -0.02672831% | Tốt hơn |
| building_train_5/atlanta_6 | 0.00402255013218 | 0.00402132858762 | -1.22154456053e-06 | -0.03036742% | Tốt hơn |
| building_train_7/singapore_6 | 0.00536712345549 | 0.00536713067793 | +7.22243890389e-09 | +0.00013457% | Xấu hơn rất nhỏ, trong gate |

## Can thiệp có hoạt động nhưng không cải thiện mục tiêu

R05 có **1948** lần đổi winner tại cùng trạng thái R05 ghé qua;
`off_to_on=0` ở cả năm ca. Trim tăng **4176 → 6015** plans. Đây là activation,
không chứng minh score tốt hơn hoặc số timestep hai trajectories khác nhau.

Tổng chênh weighted loss totals năm ca: comfort **−0.3048645998**, cost
**+0.1401623708**, carbon **+0.1911998976**. Comfort tốt hơn không đủ bù cost
và carbon. Simulator total energy cost tăng **4.8774293661** đơn vị chi phí,
carbon tăng **13.9923852915** theo đơn vị export. Không gọi đây là điện kWh.

Proxy ranking và model fan Wh không bằng reward/meter. Mức saved trước/sau
trim tính so với native plan của chính policy, không phải tiết kiệm ròng R05
so R04. Có thể giảm proxy một plan và chọn trajectory tốn hơn. Kết quả này
không tự xác định một nguyên nhân duy nhất; chưa có causal per-plan analysis,
multiple seeds hoặc holdout để quy lỗi/khẳng định significance.

## Giới hạn nguồn và nghiệm thu

User cung cấp ZIP và dán summary trong chat; bản byte summary dùng audit được
chép từ một member cố định trong ZIP. Vì vậy check summary trong/ngoài ZIP là
same-archive equality, **không phải hai lượt tải summary độc lập**. Các trường
chính khớp summary user dán. Auditor vẫn xác minh trusted local package,
source/input pins, receipts/diagnostics/reward components, strict assembly và
sáu gate. [Received provenance](r05_verified_20261210/received_provenance.json).

Đây là DEV-SMALL chạy trong Kaggle CPU, không điểm leaderboard và không phê
duyệt human release. Baseline R04 dùng chính trial này; không ghép số từ R04
trial trước. Một khác biệt rất nhỏ của baseline giữa runs không được dùng để
cộng gain qua nhiều trial.

## Bằng chứng để đọc và tái kiểm

- [Raw audit portable](r05_verified_20261210/audit.json)
- [Bảng đầy đủ và hình](r05_verified_20261210/R05_RESULTS.md)
- [JSON report](r05_verified_20261210/R05_RESULTS.json)
- [Hash manifest](r05_verified_20261210/export_manifest.json)

Hai PNG đã được mở kiểm nhãn, dấu delta và scale. R05 là một giả thuyết triển
khai đã được kiểm và không vượt baseline trên protocol này. Giữ code/history
để giải thích kết quả âm; không đổi ngưỡng hoặc chọn lại ca sau khi thấy số.
Phần B đóng góp ở protocol, audit, phân rã và quyết định theo bằng chứng;
thuật toán/controller có nguồn kế thừa và AI hỗ trợ theo provenance.
