# R21 — ablation chỉ hạ mục tiêu preheat của R19

R19 Fairbanks tăng loss1.2873% dù giảm phạt comfort41.82%. Diagnostic có
18351zone-steps nâng mục tiêu và1502zone-steps hạ, với556bước có thay đổi.
Đây là mô tả, chưa chứng minh riêng nhánh tăng gây toàn bộ regression.
R21 tách nhánh hạ để kiểm riêng phần conditioning nhẹ hơn ở đầu quãng.
Với khối nhiệt lạnh, mô hình có thể yêu cầu công suất lớn hơn nhưng cho phép
nhiệt độ không khí bước đầu thấp hơn; không diễn giải target thấp là khối
nhiệt còn ấm. Việc cắt nhánh tăng về sau có thể làm phục hồi chậm hơn.

    low_R21 = min(low_R04, low_requested_from_horizon)

Chỉ áp cùng điều kiện heating preheat của R19. Khi mô hình đòi thêm nhiệt,
giữ R04. Giữ start rule, margin, occupied/cooling targets, observer, dispatcher,
water loop và actuator limits. Không kết hợp với R20 hoặc occupancy rearm.
Tái dùng helper R19 và một hook chọn target; R19 mặc định giữ đúng phương
pháp cũ. Các artifact R19 đã chạy vẫn giữ nguyên byte/source SHA lịch sử.

Ở cùng trạng thái, target thấp hơn không đòi thêm net heat để đạt low. Nhưng
trajectory, lead_scale, thời gian bật AHU và phục hồi về sau có thể đổi; không
có bảo đảm giảm năng lượng cả episode hoặc giữ comfort. R21 không dùng kết
quả R19 làm bằng chứng hiệu quả của mình. Không chọn city/building hay đọc
occupancy ẩn. Khối nhiệt/tải dự báo vẫn là xấp xỉ của inherited model.

Kế hoạch: test target không tăng, có zone giảm, giữ high/occupied/reset/flag-off,
parity notebook và các tests R19 trước đó. Review, commit sạch, package M37.
Sau khi R20 kết thúc mới chạy R04/R21 với cùng suite/budget4200/1200, một
worker, 8640bước/arm. Dừng nếu loss/comfort xấu rõ; chỉ có mean sau10arms.
Tối đa hai competition submissions mới trong sprint rồi dừng theo user.

Nguồn: phương trình nmindui Apache-2.0 trong PROVENANCE.json, R19_RESEARCH.md
và R19_RESULTS.json. Liên hệ late-start/thermal-fabric trong CtrlX của
MorS1337/sb26-stop-heating (mechanism9, source blob đã đọc trong R20_RESEARCH).
Đây là ablation của nhóm có Codex hỗ trợ, không nhận là tái lập CtrlX hay
phương pháp mới quốc tế. Benchmark và Kaggle NOT RUN tại lúc viết.


Software checks: R19/R21 + builder đạt20passed/1optional schema skip,14dependency
warnings trong3.28s. Fixtures cần đúng trạng thái preheat đã engaged và khối
nhiệt lạnh để kiểm nhánh hạ; fixture khối nhiệt ấm ban đầu không kích hoạt và
đã được sửa, không sửa expected để che lỗi thuật toán. R19 tests vẫn đạt.
Review source đang thực hiện; chưa có kết quả simulator hoặc Kaggle R21.


Review source tĩnh độc lập PASS tại1315ccb: R19 chỉ thêm hook identity,
R21 đúng min target ở cùng state; mask/high target/learner và wiring giữ đúng.
Package M37 đã build clean-source, kiểm hashes và AST; reviewer chốt artifact
riêng trước sử dụng. Không nâng R21 thành bản chính khi chưa có đối chứng.


## Screening result and stop — 11/12/2026

Source 90d4d663c3c1d4e0667b2382d466a261a3c6aa85 froze the same R21 numerical
code reviewed at1315ccb. First Fairbanks pair completed8640steps/arm,
2964occupied steps/arm; re-audit verified both source/input/runtime/reward
bindings. R04 loss0.04234605172315174; R21 loss0.04234605083921384. Recorded
reduction0.0000020874%, absolute delta-8.8393790204e-10; comfort delta+5.7328e-9.
Only37zone-decisions were lowered across29preheat decisions, raised0.

Stopped by SIGINT after this pair, wall703.005750s, while the next baseline
was starting. This is resource screening for a negligible first-case signal,
not a loss-gate failure, five-case mean or global inferiority claim. Other
climates remain NOT RUN; partial third-arm receipt preserved. No gateway or
competition submission R21. M37 kept unchanged for reproduction.

R20 separately finished10/10arms: mean loss-0.270469%, all total-loss cases
improve but Fairbanks comfort gate fails. Its accepted Kaggle Version1 is
still Notebook Running at the final UI check. One new competition entry in
this round, no second filler entry. Stop all local research workers and
automatic restarts for user review; no new candidate queued.
