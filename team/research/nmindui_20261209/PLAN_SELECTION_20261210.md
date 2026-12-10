# Lựa chọn hướng phát triển sau review teammate — 10/12/2026

## Nguồn đã đối chiếu

- Đề xuất HeatTrimV2 H0–H3: commit d3513a3,
  [spec](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/d3513a3/docs/superpowers/specs/2026-12-10-heattrim-v2-upgrade-design.md),
  [plan](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/d3513a3/docs/superpowers/plans/2026-12-10-heattrim-v2-upgrade.md).
- Controller5flags: ac3e07c,
  [energy_opt_policy.py](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/ac3e07c/team/research/nmindui_20261209/energy_opt_policy.py).
- HeatTrim source fca98ac và R01 main3ed9a1a; byte-pinned source/provenance trong repo.
- Hai lượt technical review độc lập, read-only, lưu local ở artifacts;
  không thay human signoff. Sáu test của energy branch chạy lại đạt6/6;
  đây là contract evidence, không phải full benchmark hoặc leaderboardgain.

## So sánh phương án

| Phương án | Đóng góp dễ tách | Công triển khai/rủi ro | Khả năng kiểm trước khóa11/12 |
|---|---|---|---|
| Toàn HeatTrim H0–H3 | Chưa: mỗi bậc gộp nhiều mechanism | Cao: chuyển observer, planner, plant, schedule | Thấp;20full+OOD và debug chưa có runtime mới |
| Toàn R01+5flags energy/carbon | Chưa: exact_tou tự gộp nhiều mechanism | Vừa/cao: có code nhưng physics/proxy cần sửa | Có thể chạy nhưng không giải thích từng đóng góp |
| R01+fuel coefficient duy nhất | Rõ nếu giữ toàn phần còn lại | Vừa: month/holiday/reward-time/proxy-to-meter | Phương án tiếp nối nếu trim thiếu cơ hội |
| **R01+pressure trim bảo toàn mọiflow** | **Rõ: chỉ pressure/damper** | **Hẹp, có invariant vật lý và unit proof** | **Chọn thử trước; cần activation rồi10fullarm** |

## Những điểm cần sửa trong kỳ vọng của kế hoạch lớn

1. Giới hạn recirc ở0.7 và pump20bar trong normal HeatTrim là cơ hội điều khiển,
   chưa chứng minh năng lượng lãng phí bao nhiêu. Normal và extreme có đường
   fallback khác nhau; PID ancestor đã có economizer. Nguồn portable là12module
   team_tools +2PID=14embedded sources, không phải toàn bộ14module tự phát minh.
2. H1 gộp pump/economizer/cold-observer/setback; H2 gộp observer/planner/cost;
   H3 gộp nhiều lịch/target. Ladder này chỉ đo bundle increments. Không thể khẳng
   định từng mechanism giảm bao nhiêu%; thiếuH2 thì không đo riêng bướcH3.
3. H0 và H3 đều có online identification; đối chiếu chúng không tự tách hiệu quả
   OnlineML. B04 forecastMAE[K] và controlLoss khác target/units/trajectories.
   building0500 đã được dùng làm development, chỉ gọi stresscase layout khác,
   không dùng như frozen/unseen holdout hoặc bằng chứng online luôn hơnoffline.
4. Public0.02403 là WaterResetV2 được báo lịch sử, không tự gán cho HeatTrimH0.
   LocalR01mean0.011331 và upstreamPublic0.00953 khác protocol/dataset; không là
   cùng bảng để suy phần trăm tiến tới Kaggle0.00936 hoặc gọi trầnSOTA.
5. R01 cost+carbon khoảng98.59% tổngloss DEV-SMALL; đó là burden đã đo, không phải
   recoverable savings hoặc chứng minh preheat/margin/cutoff là nguyên nhân.
6. Không benchmark trong cùng checkout đang sửa; nguồn phải commit/pin chung,
   wrapper và research source phải nằm trong receipt. Không ưu tiên notebook
   packaging trước khi có candidate qua gate.

## Review controller energy/carbon hiện có

- exact_tou_dispatch không chỉ thay1.9: còn đổi comfortweight theo occupancy,
  thêm economizergrid, pumpproxy và hạpressure sau khi chọncandidate.
- Bảng điện/rate/normalizers có căn cứ, nhưng gas dùng7.55 cố định thay vì tháng,
  holiday không suy được chỉ từDOW và rate phải căn đúng rewardtime sau advance.
  Vì vậy gọi là approximation có nguồn, không gọi exactreward.
- Trong case coil chưa saturation, want=coil/(COIL_WK*lift)=valve*sqrt(Pbar).
  Flow nước đúng là0.108*sum(want)/3600; code dùngsum(want)/3600, overestimate
  pumpproxy khoảng9.26lần ở case này. Một pump chung còn làm ranking từngAHU
  không độc lập như proxy. Phải sửa/kiểm nếu chọn nhánh đó, không bật nguyênkhối.
- p_exact hiện chỉ giữflow zone active và hạflow zoneinactive vềfloor; returnmix
  và predictedtemperature có thể đổi, nhưng miss trả về vẫn pre-trim. Test hiện
  chưa chứng minh all-zone feasibility hoặc giữ nhiệt/công suất coil.
- EOD stored-heat có cơ sở tankcapacity nhưng không tự bảo đảm instantaneous duty,
  standingloss/futureload; test hiện kiểm idle path, chưa occupied storage branch.
- Observer/load/mass, base adaptive-margin và occupancy-release đã có ởnmindui;
  khi chuyển thể phải ghi inherited, không liệt kê toàn bộ là phát minh nhóm.

## Phương án chọn: R04 all-zone flow-preserving pressure trim

Giữ nguyên R01 chọncandidate; sau đó nếu AHU ON và cácdamper chưa chạm1:
Pnew=max(Pfloor,P*max(d)^2), dnew=d*sqrt(P/Pnew), tính trên mọizone.
VAV flow=d*Fmax*sqrt(P/Pdesign) giữ nguyên; fanpower=F*P/eff giảm trong model.
Giữ conductance/supply/coil/miss, water/recirc/SAT/discrete và observer/schedule.
Phải kiểm thực encodedfloat32, reset/flagoff và từngcase vì numericalthreshold
có thể khuếch đại sai số nhỏ; không coi phương trình là kết quả simulator.

Đóng góp được tách rõ: teammate đề xuất pressuretightening; nhóm tinh chỉnh
ràng buộc all-zone flow, triển khai module độc lập, kiểm physical/actioncontract,
thiết kế đối chứng và giải thích gain/regression. R01 vẫn là baseline Apache2.
Không nhận đây là thuật toánML mới. AI hỗ trợ và công sức thực tế ghi riêng.

Protocol, cutoff và gate đã khóa trước khi có kết quả:
[thiết kế](../../../docs/superpowers/specs/2026-12-10-nmindui-pressure-trim-design.md),
[kế hoạch](../../../docs/superpowers/plans/2026-12-10-nmindui-pressure-trim.md).
Activation288 lạnh/ôn hòa/nóng trước; nếu có hoạt động và contractđạt, R01/R04
cùng source5ca×8640. Báo toàn bộcase/components, không đổi gate theo outcome.
Nếu không đủ cơ hội hoặc không có gain: giữR01 và kết quả âm. H0–H3 giữroadmap
sau báo cáo; không biến mục tiêu chưa đo thành claim trong bài nộp.

Trạng thái lúc chọn: **R04 implementation/pairedfull chưa hoàn tất; không có
Kagglegain mới hoặc quyết định merge/release.**
