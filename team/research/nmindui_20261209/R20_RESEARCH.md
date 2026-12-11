# R20 — earned margin trên nmindui/R04

## Vấn đề, nguồn và lựa chọn

Margin hiện tại bằng clip(0.06 + 2.5*noise, 0.06, 0.5) K. Nó bảo vệ comfort
nhưng có thể giữ phòng nóng/lạnh hơn mức cần thiết sau khi đã ổn định. R08
ở nhánh khác đã thử biên theo forecast quantile; chưa có gain đáng tin để dùng
làm bản chính. R20 kiểm một cơ chế khác: cấp lại từng phần margin khi phòng
liên tục ở trong band thật, thay vì cố đổi mô hình sai số dự báo.

Nguồn ý tưởng là cơ chế 8 trong CtrlX, MorS1337/sb26-stop-heating:
https://github.com/MorS1337/sb26-stop-heating/blob/main/policies/ctrl_x.py
Đã đọc source blob 9a0d26c7d022024140b61a247c73baafd241f7e6 và README ngày
11/12/2026. Repo khai báo Apache-2.0. Tác giả báo -0.26% trên benchmark riêng;
đây không là gain của nhóm hoặc dự báo leaderboard. CtrlX kế thừa Wu, còn
R20 nằm trên nmindui/R04. Không ghép các cơ chế storage/accounting của CtrlX.

Ba cách là giảm margin cố định, cập nhật quantile, hoặc earned margin.
Chọn cách cuối để có phản hồi khi vi phạm, giới hạn nhỏ và ablation riêng.
Không sweep nhiều ngưỡng trong vòng này. Bốn giá trị giữ như cơ chế nguồn:
max 0.04 K, tăng 0.0004 K/bước sạch, giảm 0.01 K/bước vi phạm, bắt đầu sau
một giờ comfort. Phần thích nghi của nhóm yêu cầu cả nhiệt độ đo và nhiệt độ
ước lượng hiện tại nằm trong band, xóa credit khi night/startup và không đổi
setback của phòng đã được released. Cần đo riêng tác dụng các điều kiện này
nếu sau đó muốn quy gain cho từng phần.

## Phương pháp và giới hạn

    credit_z = clip(credit_z + (clean ? 0.0004 : -0.01), 0, 0.04)
    floor = BASE_MARGIN - 0.04 = 0.02 K
    relax_z = min(credit_z, min(low-real_low, real_high-high)-floor)
    low_new = low-relax_z; high_new = high+relax_z

Chặn relax không âm và chỉ dùng cho zone có band đang nằm trong band thật.
Chỉ áp relax khi cả seen và estimate đang trong band; nếu vi phạm thì
trả ngay target R04 cho zone đó, dù credit còn lại đang giảm.
Giữ grid, comfort weight, observer, flow trim và water loop. Flag-off phải
khớp R04 từng byte. Không query occupancy ẩn, không dùng reward hay tương lai
làm feature. Nhiệt độ đo có trễ nên dùng thêm estimate chỉ là guard, chưa phải
chứng minh comfort. Một bước vi phạm lấy lại 25 bước credit đã tích lũy.

Phạm vi: earned_margin.py, tests/test_earned_margin.py, evaluator/runner R20
và nhánh R20 trong builder hiện có. Không thêm dependency hoặc refactor chung.
Kiểm unit: bounded credit, phản ứng violation ở seen/estimate, band floor,
startup/night/reset, released-zone identity, flag-off và notebook/local parity.
Sau review, chạy paired R04/R20 cùng roster/source/seed và gates cũ, một worker,
explicit maxwall4200/timeout1200. Không chạy song song với R19. Nếu regression
rõ, dừng, giữ partial receipt. Chỉ tính mean sau 10 arms đủ 8640 bước.

Code/phân tích có Codex hỗ trợ, source nền và giấy phép giữ nguyên. Chưa có
runtime, gain hoặc submission R20 tại thời điểm viết. User giới hạn 1–2 lần
submission mới rồi dừng; không tạo bài nộp chỉ để đủ số lượng.


## Software checks và review trước rollout

Focused suite earned margin + builder: 10 passed, 1 optional nbformat schema
skipped trong 0.86 giây. Review source độc lập PASS: bounded credit, immediate
restore trên seen/estimate violation, margin floor, released-zone identity,
startup/night/reset, hai observer calls cho hai quyết định, zero guard và
runner đúng R04/R20. Source/package cần commit sạch; simulator/Kaggle NOT RUN.


## Full result — 11/12/2026

R04/R20 completed all five DEV-SMALL pairs at8640steps/arm, one worker.
Source ff1530841289bea4e757cbc8d4de171cdb6e0296 stayed frozen. Independent
re-audit checked10/10 source/input/runtime/receipt/reward bindings and row
counts. Wall3451.226935s; occupied steps per arm: Fairbanks2964, Denver2964,
Phoenix3117, Atlanta3121, Singapore3098. Measured CPU is retained per arm in
R20_RESULTS.json, separate from wall time.

Mean loss R04=0.011317080817151976, R20=0.01128647161910661, reduction0.270469%.
Per-case loss changes: Fairbanks-0.074087%, Denver-2.017241%, Phoenix-1.129107%,
Atlanta-0.388715%, Singapore-0.350274%. All total-loss gates pass, but
Fairbanks weighted comfort increases5.6277638358e-6, beyond original1e-6.
Mean weighted comfort/cost/carbon each decrease; this does not erase the
Fairbanks failure. KEEP_R04_EXPLORATORY_R20, no threshold changed afterwards.

M36 source/package reviews PASS, including32package checks. Kaggle accepted
Version1/scriptVersionId381305035 after successful public gateway; score still
pending at latest UI observation. Gateway reward is not an LB score. Existing
R13/R15 were directly observed Succeeded/Public0.00952, matching rounded R04.
R20_KAGGLE_STATUS.json records the Internet-UI/version-preview discrepancy
and remote code-cell hashing NOT RUN. No final-selection change.
