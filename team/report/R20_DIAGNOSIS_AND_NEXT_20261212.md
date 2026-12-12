# Vì sao R20 tăng điểm nhưng fail comfort, và hướng tiếp theo

R04 giữ làm baseline đối chứng. R20/M36 displayed0.00949 là kết quả từ ảnh
người dùng; R23/M43 chưa có score được cung cấp. Lần này không poll job R23,
không chạy benchmark hoặc đổi controller. Phân tích số học từ portable report
R20 ở9447cf5, benchmarkff15308, và source earned_margin.py; không raw-audit
lại10arms. [Các số tính lại](R20_DIAGNOSIS_20261212.json).

## Hai tiêu chí khác nhau, không có mâu thuẫn

Loss tổng gồm comfort, energy cost và carbon đã nhân trọng số. Ở Fairbanks:

| Thành phần | Delta R20−R04, âm tốt hơn |
| --- | ---: |
| Weighted comfort | +5.6277638358e-6 |
| Weighted energy cost | −1.1143379116e-5 |
| Weighted carbon | −2.5857243855e-5 |
| Total loss | −3.1372799244e-5 |

Cost+carbon giảm3.7000622971e-5, bù nhiều hơn phần comfort tăng, nên total
loss giảm0.0740867% trên ca này. Nhưng comfortgate yêu cầu tăng không quá1e-6;
delta thực lớn gấp5.63lần ngưỡng. Đó là tăng0.7871% so weightedcomfort R04,
không phải tăng0.7871K hoặc bằng chứng mọi phòng khó chịu hơn.

| Ca DEV | Total loss giảm | Delta weighted comfort | Comfort gate |
| --- | ---: | ---: | --- |
| Fairbanks | 0.07409% | +5.62776e-6 | FAIL |
| Denver | 2.01724% | −6.10610e-5 | PASS |
| Phoenix | 1.12911% | +3.32957e-7 | PASS |
| Atlanta | 0.38872% | +6.69562e-7 | PASS |
| Singapore | 0.35027% | −3.44734e-7 | PASS |

MeanDEV giảm0.270469%; riêng Denver chiếm48.20% tổng mức giảm loss tuyệt
đối của5ca. Denvercomfort cải thiện lớn, nên không mô tả R20 là chỉ đánh đổi
comfort lấy energy. Phoenix/Atlanta comfort tăng tỷ lệ tương đối lớn vì mẫu
số rất nhỏ, nhưng vẫn dưới absolutegate. Giữ ngưỡng khai báo ban đầu.

Kaggle tính một scalar trên tập đánh giá riêng; local comfortgate là ràng buộc
nghiên cứu của nhóm. Vì thế score tốt hơn không đòi mọi localcase đều qua gate.
Chưa có hidden per-case/component outputs nên không kết luận chính xác climate
nào gây score0.00949. Không biến correlation DEV/LB thành causal decomposition.

## Cơ chế source hỗ trợ, và nguyên nhân chưa được chứng minh

`earned_margin.py:_targets` nới cả hai mép target khi `seen` và `estimate`
đang trong band thật. Credit tăng0.0004K/bước sạch, trần0.04K; giảm0.01K
khi violation, reset ngoài settledcomfort. Target bảo vệ tối thiểu0.02K.
Khi violation được thấy, action target trả ngay R04; không chờ credit về0.

1. `seen` là sensor trễ; `estimate` là model replay từ issuedaction trước.
   Cả hai in-band không bảo đảm action sau relaxation giữ bước kế tiếp in-band.
   Đây là thiếu bảo đảm trong guard, chưa là event-level causal finding.
2. Relaxation làm thay đổi lệnh AHU/zone và nhiệt tích lũy trong mass. Trả target
   R04 không làm physicalstate lập tức trở lại trajectory R04. Reset credit mỗi
   ngày cũng không reset buildingmass. Không được gọi fallback là trajectory parity.
3. Cả hai band edges dùng cùng credit dù heating/cooling và sai số có thể bất đối
   xứng. Chưa có trace chứng minh mép nào gây excess Fairbanks, không tự chọn
   cold-side guard hoặc một ngưỡng outdoor theo city để chữa.
4. Controller và occupancy inference dùng chung thermal innovation. Fairbanks
   crediteddepartures đổi424→307 giữa hai trajectories. Nó cho thấy occupancy
   logic bị tương tác, không chứng minh107người bị nhận sai hoặc là nguyên nhân
   toàn bộ comfortregression. Diagnostic violation_zone_steps cũng không phải
   official occupied/person-weighted comfortpenalty.

Không tìm thấy raw R20 reward/AHU/zone traces trong các checkout/artifact roots
đã kiểm. Vì thế chưa xác định được giờ, zone, cold/warm side hay chuỗi action
gây ra phần5.63e-6. Cần raw trace đúng runff15308 để chốt cơ chế cụ thể, không
lấy log R23/R15 khác policy thay thế rồi gọi đó là R20 diagnosis.

## Vì sao không tiếp tục thử guard margin mù?

Nhánh `codex/r20-passive-reserve` đã kiểm R04/R20/R20+reserve trên Fairbanks
2016 cùng source/input. Reserve cải thiện comfort và loss so R20 trên cửa sổ
này, nhưng **loss tăng0.021158% so R04**; dừng theo gate. Signed-residual replay
Denver giảm MAE nhưng không giảm missedcoldcrossings, lại thêm falsealarms.
Không tái thử hai ý tưởng dưới tên mới hoặc mặc định mô hình dự báo tốt hơn
sẽ tăng controlscore. Cũng không so pilot1tuần với full30ngày để gán nguyên nhân.

## Chọn hướng chính: deadline-aware startup MPC trên R04

Ba lựa chọn đã cân nhắc:

| Hướng | Lợi ích/giới hạn | Quyết định |
| --- | --- | --- |
| Tiếp tục siết R20 margin | Có thể giải comfort nếu xác định đúng events; passiveguard đơn giản đã thất bại, chưa có rawtrace | Chỉ làm diagnostic trước, không mở full guard mới |
| Chờ/ghép occupied MPC R23 vào R20 | R23 đang có exploratorysubmission, mới2case; ghép làm mất attribution | Giữ frozen, chờ score và full evidence; không duplicate |
| Tối ưu lịch cấp nhiệt trước giờ làm | Khác lever: thời gian chạy AHU/ventilation và heatallocation trước occupancy, không nới occupiedmargin | **Ưu tiên nghiên cứu tiếp; chưa implementation** |

Cơ sở: trên **R04 baseline của runR23**, zero-occupancy/any-AHU-ON726steps
đóng góp93.35848/365.86989 loss-sum, khoảng25.52% của caFairbanks; zero/all-OFF
4950steps chỉ0.06311. Đây là bucket hậu nghiệm, không chứng minh tất cả là
preheat hoặc waste có thể tránh. Nó chỉ ưu tiên đo timing/capacity thay vì giảm
nightsetback khi AHU vốn OFF. Không chuyển tỷ trọng này thành dự báo LBgain.

Khác với R19: R19 giải công suất netheat hằng để đổi ramp targets; không tối ưu
chuỗi năng lượng/ventilation, và loss tăng1.2873%. Khác R09/R10: không chỉ đổi
giờ bật từng zone theo gap/mass. Khác R22/R23: các bản đó chủ yếu tối ưu settled
occupied period, còn nhánh mới đặt bài toán deadline và terminalrecovery trước
occupancy. MPC/CEM là priorart; đóng góp nhóm là formulation, adaptation và
ablation nếu triển khai, không nhận phát minh MPC.

Thiết kế nghiên cứu cần giải trước code:

- Chỉ xét khi R04 đã preheatengaged, aggregatecount hiện quan sát bằng0 và
  clock/sensors hợp lệ. Không mở một window bật sớm hơn R04; ngoài scope hoặc
  có arrival thì dùng R04. Arrivalfallback không bảo đảm phòng đã phục hồi kịp.
- Horizon tới deadline bắt đầu comfort từ metadata/clock hợp lệ; xử lý sensor
  delay một lần, không infer calendar/hiddenweather/occupancyseed.
- Tối ưu cả chuỗi ON/OFF và pressure/SAT/recirculation/zoneheat có giới hạn,
  tính fan/chiller/ventilation/pump và terminalair+mass. Giữ watercommand R04;
  dự báo tank/deliveredcoil còn thiếu phải đưa vào uncertainty/abstention.
- Chỉ dùng mô hình công khai/đã học từ observations. Mọi rollout là puremodel,
  không cập nhật realobserver/occupancy state. Referencefuture là approximation
  được công bố, không gọi đó là exact futureR04. Closedloop baseline thật vẫn
  là một armR04 chạy riêng trên cùng input.
- Không nới occupiedcomfortmargin, không đưa earnedmargin vào candidate đầu.
  Require feasibility cho cả cold/warmband và terminalmass với reserve bảo thủ;
  infeasible/uncertain/timeout thì giữ R04action. Feasibility trong model không
  phải comfortguarantee ngoài simulator.

## A/B/C làm tiếp theo thứ tự nào?

**B trước:** dùng rawff15308 nếu có để phân loại excesscomfort R20 theo timestamp,
occupiedweights, cold/warm side, startup/settled, room và past-issuedactions;
kiểm sensor/reward alignment. Xuất counterfactual chỉ để phân tích, không oracle
feature. Đồng thời phân loại zero-occupancy ON của R04 theo engagement thật,
để xác nhận có startupopportunity trước khi viết optimizer.

**A:** khi opportunity được xác nhận, viết puredeadline/heatcapacity/air-mass
rollout và các counterexamples cho delay, coldmass, saturateddelivery, unexpected
arrivals. Không dùng forecast residualMAE thay metric missedcomfort.

**C:** sau design/source review, mới ghép startupplanner optional trênR04,
kiểm flag-off/reset/notebookparity và boundedruntime; chưa ghép R20/R23/hydraulic.

Pilot đề xuất phải freeze trước chạy: R04 vs startupcandidate, Fairbanks2016,
600s/arm/1200s total,1worker/thread,0retries. Gate gain>=0.1%, delta total<=1e-7,
delta weightedcomfort<=1e-6, realactionactivation, source/input/CSV integrity,
zero guards. Cần có startupopportunity trong window; nếu không có thì báo
INSUFFICIENT_OPPORTUNITY, không tự kéo horizon hoặc đổi case sau khi nhìn loss.
Atlanta2016 regression-only sau primarypass; full5ca×8640 chỉ sau cả hai màn.
R04 còn nguyên. Đây là protocol dự kiến, **chưa chạy** và không tự promote.

Từ displayedR20=0.00949 còn cần khoảng1.1591% để tới0.00938. Chưa có bằng
chứng nhánh này đạt mức đó. Mốc tiếp theo là chứng minh một cơ chế giảm energy
mà không vượt comfortgate, không hứa một score cụ thể. Nếu R23 có kết quả,
đánh giá nó độc lập rồi mới cân nhắc composition với ablation riêng.
