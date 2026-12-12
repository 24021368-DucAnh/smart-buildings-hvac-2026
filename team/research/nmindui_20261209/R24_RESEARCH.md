# R24 / M44 — Optimal start by AHU, 12 Dec 2026

Parent [43d7a91](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/43d7a91e14ffb1232bf302ff90c7422a974183eb).
R04 is the control. R22 and R23 plan during settled occupancy. R19 and R21
changed heating targets once engaged. R24 decides when an AHU should start.
No change to default policy, the observer, the official scorer or the simulator.

In the R23 Fairbanks R04 arm, summing -agent_reward at local timestamps
03:00 through 05:55 gives 86.10094 out of 365.86989. All 19 occupied
06:00 snapshots have a minimum zone temperature below 294 K. The 23.53%
share is exposure, not potential savings. Logs are for diagnosis only.

## Hypothesis and controller

A common start based on the coldest room can run some AHUs unnecessarily.
Use the optimal-start principle in [PNNL-20761](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-20761.pdf)
and [PNNL-33134](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-33134.pdf).
The finite search, implementation, analysis and tests are AI-assisted.
R22 supplies the thermal, airflow and marginal pump equations. See
[PROVENANCE.json](PROVENANCE.json) for nmindui V2, Apache-2.0. No external
paper code copied. Human hours unknown.

* Only consider deferring an R04 heating call before comfort mode with a
  measured zero headcount, clock and observed outdoor/water temperatures.
  The upstream observer has already replayed the pending action.
* Let W be ticks to morning start and N = W - 3 for R04's reserve. Require
  W - d to cover the unscaled R04 lead of the coldest room in this AHU.
  Enumerate OFF prefixes d and nine fixed pressure levels. Each remaining
  step ramps toward the lower buffered band from the predicted air state.
  Simulate coil limits, air and thermal mass. Reject any room outside either
  buffered edge at N. If no immediate-start profile works, keep R04.
* Compare against the cheapest feasible zero-delay profile. Add positive
  deficits in terminal stored heat to the energy proxy in W-steps, summed
  by room as (T_ref-T)+ / gain + coupling * (M_ref-M)+ / MASS_RATE.
  Only a strictly cheaper delay permits one OFF command. Replan at the
  next observation. Once heating starts, leave dispatch to R04. The
  planning comparator is a proxy, not a replay of future R04 decisions.

A 04:30 decision for a 06:00 opening has 18 ticks and a 15-tick forecast.
For a room at 287 K with target 293.285 K, the nominal lead is 11 ticks,
so the search permits at most 7 ticks of delay. This is a synthetic example.
Weather and disturbance stay fixed, water stays at min(observed,332 K),
and other AHUs use previous pump demand. A cooling tank, shared return
air and model error can invalidate the forecast. Delayed demand may rebound.

## Prospective screen

One Fairbanks DEV-SMALL pair, R04 then R24, 8640 steps each, one worker,
1800 seconds maximum, no retry. Require verified receipts, zero guarded
actions, positive deferrals, at least 0.1% relative loss reduction and
weighted comfort delta <= 1e-6. Report energy and carbon separately.
Even a pass cannot promote the candidate. No other case, holdout, upload
or second iteration. Preserve failed results. Reproduction from frozen source
requires a fresh experiment prefix.

    python -m team_tools.run_nmindui_r24 --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r24-fairbanks-20261212-01 --max-wall-seconds 1800

## Kết quả kiểm chứng ngày 12/12 và hướng nghiên cứu

[Đối chứng Fairbanks](R24_RESULTS.json) trên 115582d. Giữ nguyên receipt của
lượt gián đoạn. Sau khi máy mất kết nối, Dũng cho phép chạy bù riêng R24
trong 720 giây. Lượt bù hoàn thành trong 343,54 giây. Đã đối chiếu SHA,
dữ liệu, cấu hình, môi trường, 8.640 timestamp, thời tiết, headcount,
reward và số bước AHU với R04 đã hoàn thành. Hai bên đều có 2.964 bước có
người và 0 guarded steps. Mỗi lần chỉ dùng một worker. Chưa có mean năm ca.

| Chỉ số trung bình mỗi bước | R04 | R24 | Thay đổi tương đối |
|---|---:|---:|---:|
| Loss | 0,04234605 | 0,04214947 | −0,4642% |
| Chi phí có trọng số | 0,01194969 | 0,01189018 | −0,4980% |
| Carbon có trọng số | 0,02968133 | 0,02954026 | −0,4753% |
| Phạt comfort có trọng số | 0,00071503 | 0,00071903 | +0,5601% |

R24 hoãn 651 quyết định AHU. Thực tế giảm ròng 647 bước AHU bật.
Chênh lệch comfort +4,005 × 10⁻⁶ vượt mức +10⁻⁶. Giữ R04. Chi phí
điện tăng 1,29%, chi phí gas giảm 0,46%. Tổng chi phí đo được giảm 0,29%.

### Vì sao mức giảm ròng nhỏ

Tính tổng −agent_reward theo giờ ghi trong reward_components.csv. Trước
06:00 trong khoảng 03:00–06:00, R24 giảm 8,4331 đơn vị loss. R24 tăng
3,8990 từ 06:00 đến 09:00, tăng 2,8246 từ 09:00 đến 19:00 và tăng 0,0110
trong thời gian còn lại. Khoảng 79,86% phần giảm bị bù trừ. Tổng giảm
1,6985. Đây là phân rã theo thời gian, chưa xác định quan hệ nhân quả.

Chia ngày theo max(total_occupancy) trong log, gồm cả hai ngày biên không
đủ 24 giờ. Với R04 Fairbanks, 5 ngày có người sau ngày trống đóng góp
84,06% phạt comfort. Tuy vậy, chính các ngày có người liên tiếp đóng góp
+0,07691 vào chênh lệch tổng phạt R24, còn nhóm sau ngày trống giảm 0,04231.
Trên log R04 Denver lưu từ r23-full-20261212-01-003, nhóm sau ngày trống
chỉ chiếm khoảng 0,89% phạt comfort. Không suy ra một quy tắc cố định theo
thứ trong tuần. Các thống kê này chỉ phục vụ phân tích sau chạy.

### Giả thuyết ưu tiên, chưa triển khai

**Tối ưu cả chu kỳ khởi động và phục hồi.** R24 dùng chi phí dự báo đến
trước giờ mở cửa và ước lượng nhiệt còn thiếu ở cuối khoảng dự báo. Hãy so
sánh với phương án tối ưu đến ba giờ sau mở cửa, cộng chi phí phần nhiệt còn
thiếu sau đó. Chấm cả nhiên liệu, điện quạt, bơm dùng chung và comfort khi
có người. Thử nhiều kịch bản người đến và sai số nhiệt lấy từ quá khứ. Dùng
trạng thái khối nhiệt và sai số dự báo để quyết định thời điểm bật từng AHU.
Giữ nguyên quyền ghi action của A/B/C. R13 chỉ nới trần thời gian khởi động,
R23 tối ưu trong giờ ổn định và R24 chỉ quyết định hoãn lệnh bật đầu tiên.

1. Kiểm tra trên log theo thứ tự thời gian xem mô hình nhiệt có dự báo được
   nhiệt độ lúc mở cửa và 1–3 giờ sau đó tốt hơn mô hình R04 hay không.
   [Bacher và Madsen](https://doi.org/10.1016/j.enbuild.2011.02.005) mô tả
   cách chọn mô hình nhiệt kết hợp vật lý và dữ liệu.
2. [Parisio và cộng sự](https://people.kth.se/~kallej/papers/hvac_case13.pdf)
   dùng nhiều kịch bản cho bất định về người và điều kiện môi trường.
   Chỉ dùng cảm biến hợp lệ và lịch sử khi suy luận. Giữ R04 khi thiếu dữ liệu.
3. [Ma, Zou và Li](https://doi.org/10.1016/j.jprocont.2021.09.008) nghiên cứu
   phối hợp AHU và VAV. Ý tưởng mở rộng ở đây là xét chung cả tải HWS.
   [CtrlX](https://github.com/MorS1337/sb26-stop-heating) đã có ý tưởng
   khởi động theo nhiệt tích trữ. R20 đã dùng cơ chế margin của CtrlX.
   Không quy đóng góp mới hoặc chuyển điểm của họ sang nhóm.
4. Nếu được duyệt riêng, đối chứng R04/R24/phương án mới trên cùng kịch bản.
   Đo tổng loss, từng thành phần, mức bù trừ sau mở cửa và sai số phòng lạnh
   nhất. Không đưa kết quả phân tích sau chạy hoặc điểm public vào inference.

Phân tích có hỗ trợ AI. Không mở holdout, không thay simulator và không chạy
thêm một vòng cải tiến nào trong lần chấm này.
