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
Activation288 lạnh/ôn hòa/nóng trước; nếu cả3 không hoạt động trong cửa sổ
Chủ nhật→Thứ hai06:00, protocol bổ sung trước outcome cho phép đúng1cặp Denver
8640 để kiểm cơ hội qua tuần làm việc (không suite mean). Khi có hoạt động và
contractđạt, R01/R04 cùng source5ca×8640. Báo toàn bộcase/components, không đổi gate theo outcome.
Nếu không đủ cơ hội hoặc không có gain: giữR01 và kết quả âm. H0–H3 giữroadmap
sau báo cáo; không biến mục tiêu chưa đo thành claim trong bài nộp.

Trạng thái lịch sử lúc chọn (không phải trạng thái hiện tại): **R04 implementation/pairedfull chưa hoàn tất; không có
Kagglegain mới hoặc quyết định merge/release.**


## Cách phối hợp A/B/C đến khóa kỹ thuật

Chọn một nhánh thực nghiệm chung có phân vai, thay vì hai người tuning leaderboard
độc lập và một người nghiên cứu tách rời. Thời gian ngắn cần cả implementation,
bằng chứng và diễn giải; ba người vẫn có sản phẩm độc lập để trình bày đóng góp.
AI đang hỗ trợ thực hiện các phần kỹ thuật, bảng dưới là trách nhiệm nhóm cần
kiểm tra và hiểu, không phải xác nhận ba người đã tự viết hoặc hoàn thành.

| Người | File/sản phẩm chịu trách nhiệm đọc, kiểm và hoàn thiện | Đầu vào → đầu ra | Thứ tự và điều kiện xong |
|---|---|---|---|
| A: airflow và action contract | `pressure_trim.py`, `tests/test_nmindui_pressure_trim.py` | R01 plan + metadata → phép biến đổi P/d và chứng minh all-zone flow | Kiểm phương trình, mọi zone kể cả inactive, encoded float32, floor/OFF/flag-off/reset; giải thích được vì sao nhiệt dự đoán giữ nguyên |
| B: thực nghiệm và bằng chứng | `team/evaluate_nmindui.py`, `team_tools/run_nmindui_pressure.py`, tests runner; portable `R04_RESULTS.json` | frozen source/config + fixed roster → receipts và bảng từng ca hợp lệ | Chạy activation trước; chỉ chạy full nếu có hoạt động; kiểm đủ 10 arm, pins, guard, components và gate; không lấy subset mean |
| C: controller và kết luận hệ thống | `pressure_trim.py`, `R04_RESULTS.md`, `team/README.md`, `PROJECT_KNOWLEDGE.md` | hợp đồng A + bảng B → giải thích gain/regression, quyết định giữ R01 hay đề nghị review R04 | Kiểm pressure/damper là hai field duy nhất đổi, các action plant giữ; chỉ đóng gói notebook sau evidence và quyết định release riêng |

A/C cần thống nhất ownership khi sửa cùng module: C sửa implementation, A sửa test
và review; không đồng thời sửa cùng file. B chạy benchmark khi source đã commit
và đứng yên; A/C viết giải thích/test trong nhánh khác nếu cần, không sửa checkout
đang chạy. Không có nhiệm vụ đua điểm không giới hạn hoặc mở frozen holdout.

- **10/12:** khóa cơ chế và gates, hoàn thành code/tests/review; activation lạnh,
  ôn hòa, nóng. Giữ baseline R01 làm đường lui.
- **11/12 trước 14:00:** nếu activation đạt, ưu tiên hoàn tất paired DEV-SMALL;
  xem từng case và components. Nếu không đạt hoặc lỗi kỹ thuật, ghi trạng thái
  thật, chẩn đoán trong budget; không cố lấy gain bằng đổi nhiều cơ chế.
- **11/12 14:00–18:00:** kiểm tra source-only, attribution, bảng kết quả và phản
  biện chéo A/B/C. Nếu còn thử mới phải có protocol riêng và đủ giờ kiểm.
- **11/12 20:00:** đề xuất khóa kỹ thuật, dành thời gian viết report tới hạn
  23:30 thứ Hai 14/12. Đây là mốc điều phối, không phải runtime đã đo.

Nếu activation không có cơ hội, một kết quả âm có giá trị hơn việc tích hợp no-op.
Hướng nối tiếp ưu tiên là **một coefficient electricity/gas duy nhất** có proxy
và timing được kiểm, giữ observer/grid/schedule cố định; cần chốt protocol mới
trước kết quả. HeatTrim H0–H3 và predictor nằm trong roadmap sau báo cáo, không
chạy song song nhiều nhánh để chọn lại chỉ những kết quả đẹp.

## Cấu trúc phát triển và cách kể đóng góp

Đường thực thi thử nghiệm: R01 nguyên bản → subclass R04 chỉ pressure/damper →
wrapper chọn policy và xuất diagnostics → B02 chạy scenario → strict assembler
→ báo cáo quyết định. Module vật lý, runner và bằng chứng tách nhau để có thể
thay một module mà vẫn giữ baseline và phương pháp đo.

Báo cáo nên trả lời theo thứ tự: (1) khoảng hở pressure grid của baseline là gì;
(2) ràng buộc nào bảo toàn dịch vụ từng zone; (3) kiểm được điều đó sau encoding
ra sao; (4) có thực sự kích hoạt và giảm loss trên từng khí hậu không; (5) có ca
nào xấu đi và có đạt gate không. Không dùng số dòng code, việc nhúng notebook,
hay riêng test pass làm bằng chứng cải thiện bài toán.

Đóng góp có thể chứng minh gồm thiết kế ràng buộc điều khiển, triển khai có thể
bật/tắt, bộ kiểm vật lý/action và đối chứng có provenance. Mức claim hiệu quả chỉ
đến phạm vi DEV-SMALL thực sự đã chạy. Không gọi đây là ML mới, SOTA hoặc cải
thiện leaderboard khi chưa có bằng chứng tương ứng.


Trạng thái và công việc hiện tại: [R04_TEAM_PLAN](../../R04_TEAM_PLAN.md).
