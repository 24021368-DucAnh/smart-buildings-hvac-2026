# R08: dự báo nhu cầu nhiệt nước trước khi target làm nước nguội

R08 là candidate có Codex hỗ trợ, chưa chạy unit/smoke/full/competition. R04 giữ baseline. Đây là hướng nghiên cứu khả thi về mặt cơ chế, chưa là tối ưu năng lượng hay kết quả0.00938.

## Tại sao đổi hướng từ R07?

R07 giảm water target dựa trên tải hiện tại và pressure9, nhưng full ghi điệncost tăng10.07494, gas chỉ giảm0.86882. Contract không lỗi vẫn có thể thua reward. Không quy điện tăng toàn bộ cho pump vì raw reward CSV thiếu meter riêng. R08 thử cơ chế khác: giữ nhiệt đủ cho coil khi **target R04 sắp làm nước nguội**, tránh chờ đến khi áp lực thực đã vượt9 mới boost.

R04 có hai thời điểm khác nhau: tính pressure từ water sensor hiện tại, sau đó quyết định target332/350. Nước trong bồn chưa đổi ngay theo target. Nếu current water350 cho pressure<9, baseline có thể thôi boost, nhưng khi nước nguội về332 cùng tải sẽ cần pressure>9. Cơ chế threshold phản ứng trễ này tồn tại trong source; tần suất và gain trên R04 thật chưa đo được từ các meter tổng.

Ví dụ đại số xây dựng, không là observed episode: Q16000W, supply294K, water hiện tại350K. Current pressure khoảng5.35, nhưng predicted pressure tại332 khoảng11.61. Target cần nằm khoảng337K để giữ9. Các con số chính xác/nguồn được ghi trong research evidence; không chạy policy để tạo ví dụ này.

## Công thức và invariants

```text
Tneed = max_i [S_i + Q_i/(COIL_WK*sqrt(9/1.03))]
T08 = max(T04, clip(Tneed,332,350))
```

Tneed>350 thì giữ R04 và ghi infeasible; không hứa pressure9. Tneed<=T04 thì giữ nguyên, đặc biệt không rút ngắn boost350 của baseline. Requested coils đã bị dispatcher giới hạn, không phải tải tương lai vô hạn. Chỉ tăng effective native water target, có ceiling qua normalizer/protobuffloat32. Missing metadata/zone/role giữ R04 và ghi lỗi. Current nonwater action và delivered-heat history cùng state giữ nguyên; future comfort/gas/electricity có thể đổi.

```mermaid
flowchart LR
  O[Metadata + current/past observation] --> R[R04 AHU/VAV plans và actions]
  R --> Q[Copy requested coils/supply toàn building]
  Q --> T[Tneed tại pressure9]
  T --> C{Target R04 đủ?}
  C -->|Đủ / idle / infeasible| K[Giữ R04]
  C -->|Thiếu và332..350 khả thi| U[Chỉ nâng water target native]
  U --> F[Future plant dynamics: phải đo full]
```

Rủi ro: tăng target sớm có thể tiêu thêm gas, tăng thermal storage/heat loss hoặc đổi recovery theo hướng không lợi. Same-state algebra không dự đoán final reward. Không gọi pressure9 là optimum hoặc safety guarantee. Không thêm occupancy/city switch hậu nghiệm.

## Đóng góp A/B/C đã triển khai

| Vai | File và công việc | Cách kiểm |
|---|---|---|
| A: zone–coil | `anticipatory_boost.py`, `test_r08_anticipatory_boost.py`: aggregation, direction, flags/reset, native ceiling, action/history identity | User unit; crafted formula case không thay real activation |
| B: evaluation/pump | `evaluate_nmindui_r08.py`, `run_nmindui_r08.py`, `audit_r08_results.py`, contract tests | Source-bound audit5pairs8640; activation raised_steps; original reward gates |
| C: plant/release | `build_kaggle_r08_cpu.py`, `build_r08_milestone.py`, guide, immutable source package/M18 | AST/hash/notices/dependency checks, user gateway/full/score; R04 rollback |

Đây là phân công vai trò, không tự nhận mọi dòng do cá nhân A/B/C viết hoặc suy human hours. Code kế thừa nmindui/starter kit giữ nguồn/Apache-2.0, phần bổ sung có Codex hỗ trợ.

## Những hướng đã loại trước khi chạy

Recirculation>0.7 bị public simulator/scenario config clamp về0.7. Không phát hành một thay đổi chỉ vượt cap. Raw R04 Fairbanks có median unweighted zoneT294.088K khi global occupancy>0;4.42% zone-steps dưới294. Không có bằng chứng “margin dư0.5K” để giảm mù. Global occupancy khác zone occupancy; đây không là official comfort statistic. Rút safety pressure3% có giới hạn đòn bẩy và không được chọn làm toàn bộ lời giải1.47%.

## Đối chứng cần đạt

R04/R08 cùng source/input và năm ca/8640. Unit/smoke trước, full gate gốc giữ nguyên. Phân rã comfort/cost/carbon cùng actual electricity/gas meters. Candidate chỉ được xét tích hợp nếu có bằng chứng cải thiện, không vì công thức nghe hợp lý. Nếu R08 không đủ điều kiện, giữ R04 và ghi kết quả âm vào report.
