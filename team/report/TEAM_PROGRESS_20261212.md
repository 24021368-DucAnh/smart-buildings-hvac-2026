# Thành quả và nghiên cứu mới của nhóm — 12/12/2026

**Điểm tốt nhất trong ảnh người dùng cung cấp là R20 EarnedMargin M36: 0.00949.**
R04 tiếp tục là baseline đối chứng. Mục tiêu0.00938 chưa đạt. Trang này thay
các trạng thái “chưa có gain leaderboard” và “R18 chưa chạy” trong handoff11/12.
Không sửa các receipt lịch sử hoặc mặc định mọi candidate đều đã merge main.

## 1. Điểm Kaggle đã được cung cấp

Nguồn: ảnh submissions do người dùng gửi ngày12/12, SHA256 nằm trong
[ledger JSON](TEAM_PROGRESS_20261212.json). Chưa đọc lại live UI hoặc bind
remote executable trong đợt cập nhật này. Trạng thái RUNNING dưới đây chỉ là
trạng thái trên ảnh, không phải xác nhận job hiện vẫn live.

| Notebook | Trạng thái trên ảnh | Điểm hiển thị |
| --- | --- | ---: |
| R20 EarnedMargin M36, source b6c2952 | Succeeded | **0.00949** |
| R18 Rearm M34 | Succeeded | 0.00952 |
| R13 EmptyRecovery M25 | Succeeded | 0.00952 |
| R15 RecoveredPulse M29 | Succeeded | 0.00952 |
| PressureTrim | Succeeded | 0.00952 |
| R23 ExpectedRegret M43, source c012510, benchmark c3916a8 | Notebook Running | Chưa có |

So từ displayed0.00952 xuống0.00949: giảm0.00003, xấp xỉ0.3151%.
Từ0.00949 đến0.00938 còn0.00011, xấp xỉ1.1591%. Đây là số học từ score
đã làm tròn, không phải ước lượng chính xác gain nhân quả hoặc dự báo R23.

Identity đối chiếu Git: [R20 version381305035](https://www.kaggle.com/code/dxngcm/team3-r20-earnedmargin-m36?scriptVersionId=381305035)
và [R23 version381420745](https://www.kaggle.com/code/dxngcm/team3-r23-expectedregret-m43?scriptVersionId=381420745)
lấy từ receipt đã công bố. Ảnh không hiển thị version ID; chưa chứng minh
độc lập rằng ảnh thuộc đúng executable hash của hai receipt này.

## 2. Đã phát triển gì, thay vì chỉ tích hợp?

### R20 — thích nghi biên comfort bằng credit có phản hồi

[Thiết kế và kết quả R20](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/9447cf5/team/research/nmindui_20261209/R20_RESEARCH.md)
ghi rõ ý tưởng earned margin từ mechanism8 của CtrlX/MorS1337, Apache-2.0.
Nhóm thích nghi cơ chế đó lên nmindui/R04: cả nhiệt độ đo và ước lượng phải
ở trong band, trả lại target R04 ngay khi vi phạm, reset khi night/startup,
không thay setback của zone đã released. Credit tăng0.0004K/bước sạch,
giảm0.01K/bước vi phạm, tối đa0.04K; margin tối thiểu0.02K.

Đóng góp có thể trình bày: lựa chọn vấn đề biên an toàn còn dư, adaptation
vào controller khác, thiết kế guards/state lifecycle, implementation và
đối chứng R04/R20. Không nhận phát minh earned-margin hoặc quy riêng toàn
gain cho các guards chưa được ablate riêng.

Portable report ghi đủ10arms×8640, mean loss0.011317080817151976 →
0.01128647161910661, giảm**0.270469% DEV**. Cả5ca giảm total loss.
Tuy nhiên Fairbanks weighted comfort tăng**5.6277638358e-6**, vượt ngưỡng
gốc1e-6. Vì vậy quyết định lịch sử KEEP_R04_EXPLORATORY_R20 vẫn đúng;
score0.00949 mới không xóa failure hoặc tự động chứng minh comfort an toàn.

### Tách observer khỏi decision và occupancy inference — M39/M40/M41

[Handoff nghiên cứu](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/b300f9f/team/HANDOFF_M39_M41.md)
đã có ablation2×2: sáu tham số thermal observer và17tham số decision của
V10, cùng R04 pressure trim. Nhóm còn triển khai hai observer nhận cùng
issued actions: một phục vụ điều khiển nhiệt, một cung cấp occupancy innovation.
Đây là câu hỏi và counterfactual riêng; tham số chuyển từ V10 vẫn thuộc nguồn.

M39 observer-only giảm Fairbanks pilot khoảng0.276%, nhưng Atlanta comfort
tăng4.113e-6 nên dừng. M40 hai cấu hình chéo không vượt parent theo gates;
M41 warm-side check sửa0lệnh nên không có gain riêng. Chín rollout2016steps
được ghi trong handoff; không là full-roster hoặc leaderboard mới. Các kết quả
âm giúp phân biệt lợi ích do observer hay policy, tránh nhập cả notebook rồi
nhận mọi improvement là của nhóm.

### R22/R23 — chuyển từ quyết định một bước sang MPC theo horizon

[R22](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/383c331/team/research/nmindui_20261209/R22_RESEARCH.md)
tối ưu12bước5phút bằng CEM, ba block20phút; replan từ quan sát mới và chỉ
phát action đầu. Có terminal air/mass debt và guards theo mô hình; giữ online
learner/water loop kế thừa. Source tự triển khai NumPy, ý tưởng MPC/CEM là
prior art, không phải thuật toán do nhóm phát minh. R22 mới có2cặpfull-length:
Fairbanks total loss giảm0.0530%, Denver0.0131%; carbon tăng ở cả hai.
Nhóm chủ động dừng để ưu tiên sửa objective, không gọi đó là full mean.

[R23](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/43d7a91/team/research/nmindui_20261209/R23_RESEARCH.md)
thay surrogate30000W/K bằng expected normalized regret theo comfort/cost/carbon
công khai. Tính occupancy shares có điều kiện trên count quan sát, analytic
Gaussian shortfall với truncated-normal moments, explicit modes và cùng
normalization reference qua horizon. Đây là phát triển objective/solver thật,
không chỉ thay hệ số1.9. Gaussian scale, occupancy shares, weather/load/water
forecast vẫn là xấp xỉ; không có chance guarantee hoặc mô hình burner/tank đầy đủ.

Portable report R23 có4arms/2ca×8640: Fairbanks giảm**0.193893%**, Denver
**0.037170%** so R04 cùng run. Hai ca qua original total/comfort limits;
Denver comfort vẫn tăng2.0947126e-7, không được nói mọi component đều giảm.
Phoenix baseline bị gián đoạn, chưa có full5ca mean/gates. M43 gateway đã
được receipt báo thành công; gateway reward không phải leaderboard score.
Ảnh mới vẫn chưa có điểm R23. Không suy R23 đạt0.00938.

### Nhánh thủy lực và composition

[Hydraulic trim](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/11908c3)
ghi một full-length Fairbanks pair giảm loss0.013339%, comfort giảm rất nhỏ.
Chưa xác minh full5case/điểm mới trong lượt cập nhật này; những log “đang chạy”
cũ không xác nhận tiến trình hiện tại.
[Earned+hydraulic](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/1830adc)
là nhánh composition có kiểm parity và prospective protocol riêng. Không
cộng gain hai module, không gán score0.00949 của R20 cho composition chưa đo.
Protocol nhánh này có tolerance khác; không trộn với historical strict gates.

## 3. Những hướng đã kiểm và dừng

| Hướng/nhánh | Kết quả công bố đã đọc | Cách hiểu đúng |
| --- | --- | --- |
| R18 rearm | Fairbanks2016hai rewardCSV giống nhau, activation0; dừng pilot | Ảnh M34 sau đó0.00952; handoff NOT RUN cũ đã lỗi thời |
| R19 model preheat | Fairbanks8640loss tăng1.28733%, comfort giảm41.82% | Nhiệt độ phục hồi tốt hơn chưa chắc giảm objective; reject |
| R21 lower-only preheat | Chỉ37zone targets đổi, Fairbanks gain0.0000020874% | Tín hiệu gần như0 trên ca này, không kết luận mọi climate |
| Directional buffer /m29-realization-study | Directional loss xấu hơn; half-noise vi phạm comfort1e-6 | Không promote hoặc gọi sửa observer là chắc tăng điểm |
| Partial-departure consensus | Fairbanks pilot gain0.20321%, comfort tăng1.40991e-6 | Fail comfort, không full |
| V10+R04trim2×2 | Fairbanks gain1.10387% so R04, comfort tăng8.14494e-5 | Fail comfort; tách upstream-only gain khỏi team trim |
| R20 passive reserve | Fairbanks2016loss tăng0.021158% so R04 | Không dùng sửa comfort của R20 làm bằng chứng total gain |

Các M35/M36/M37/R20 bị trùng tên giữa branches. Lookup bằng branch + selected
policy + sourceSHA/controlSHA. Ledger pin15remote tips để lần sau không so nhầm.

## 4. Đóng góp của nhóm nên ghi trong báo cáo

- **A — zone/thermal:** thiết kế target/comfort modifications, xử lý model và
  observer interactions, flag-off/reset/invariants, phân tích ca regression.
- **B — phương pháp và objective:** paired ablation, nguồn/CSV/receipt binding,
  tách comfort/cost/carbon; research normalized expected regret và uncertainty.
- **C — composition và delivery:** pressure/hydraulic/plant interfaces, notebook
  parity/manifests/gateway/version receipts, bảo toàn baseline và deployment.

Đây là nhóm công việc, không suy mỗi thành viên trực tiếp viết tất cả module
trong vai đó. Chỉ gán tác giả cá nhân khi có work log xác nhận. Nhóm từng có
base A/B trước nmindui; không xóa lịch sử đó, cũng không nhận nền nmindui là
do nhóm xây. Source/research/testing có AI hỗ trợ, giờ công chưa biết.

Cách trình bày có bằng chứng: “Nhóm xây và đánh giá các baseline ban đầu,
sau đó kế thừa controller heat-balance công khai. Trên nền này nhóm thực hiện
pressure trim, adaptation earned margin và các đối chứng tách observer/decision;
đồng thời phát triển MPC theo normalized expected regret. R20 đã có score
0.00949 trong ảnh submission, tốt hơn0.00952 của bản pressure trim. Một số
nhánh không vượt comfort gates và được giữ làm kết quả nghiên cứu âm.”

## 5. Tiếp theo và giới hạn lần cập nhật này

1. Khi R23 có score, bind đúng version/control hash rồi cập nhật; không tạo
   duplicate run từ trạng thái RUNNING trên ảnh.
2. R20 là best reported submission trong ảnh; R04 là baseline. Muốn promote
   theo strict protocol còn phải xử lý/kiểm comfort Fairbanks, không hạ gate
   sau kết quả. Nếu nghiên cứu tolerance mới, khai báo prospectively riêng.
3. R23 cần các ca còn thiếu và phân tích uncertainty/normalization; chưa có
   đủ bằng chứng full-roster. Giữ stopped receipts và source đúng lúc chạy.
4. Follow-up startup/deadline MPC và partial heat allocation mới là hypothesis
   trong R23_RESEARCH, chưa có R24 implementation/run được kiểm ở đây.

Lần này fetch/đọc source và portable reports, kiểm số học/identity, cập nhật
docs/Notion. Không chạy lại benchmark, không tái audit raw datasets, không đổi
controller, không submit hoặc merge main. Giữ nguyên historical resultJSON;
trạng thái mới từ ảnh được lưu riêng để không làm giả receipt cũ.

## Snapshot Git đã đọc

| Nhánh | Tip đã fetch |
| --- | --- |
| `codex/r18-occupancy-rearm` | [1aa2ef9](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/1aa2ef98ed3efacf60e396f188142dbd0c6e0200) |
| `codex/r18-takeover-evidence` | [85800bf](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/85800bf58ad5f10a0deef53b803e24db30de6e75) |
| `codex/r18-team-evaluation` | [55e98df](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/55e98dfdc41fe59c723761b50025b48fe0d562f0) |
| `codex/m29-realization-study` | [c27cbb5](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/c27cbb5accca06180043ed7ca70cf12663c012a1) |
| `codex/r19-model-preheat` | [02a7522](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/02a7522688e828ef59acc7627844dfe7eed893e2) |
| `codex/r20-earned-margin` | [9447cf5](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/9447cf5e0ee4a2d8e7a90d6a2412bd92b4b5af58) |
| `codex/r21-conservative-preheat` | [58bfc1d](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/58bfc1d8abc62a1e79314fbf49dbccceacebc78b) |
| `codex/partial-departure-consensus` | [e5e40b8](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/e5e40b8c455e4189f54e2e53bafa5acf407625c5) |
| `codex/v10-observer-ablation` | [a9b7564](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/a9b7564115d276e242c11bd6067543286e4cd4b1) |
| `codex/r20-passive-reserve` | [e5d22eb](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/e5d22ebbd02998570c8295104ddca14ef05a502c) |
| `codex/independent-occupancy-observer` | [b300f9f](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/b300f9fce31a54103a95d86169dcc027edcd80ca) |
| `feature/hydraulic-energy-trim` | [11908c3](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/11908c376a9c7e6e2cfbeda6e381ef6654ba0f10) |
| `feature/earned-hydraulic` | [1830adc](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/1830adced9db095b0969fc345579ee83c43e386f) |
| `codex/r22-economic-horizon` | [383c331](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/383c3310c8c3b65a71c632a3f10fbfe6c99dcc4d) |
| `codex/r23-expected-regret` | [43d7a91](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/43d7a91e14ffb1232bf302ff90c7422a974183eb) |
