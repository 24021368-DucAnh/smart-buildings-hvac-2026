# R08 — biên dự phòng từ sai số dự báo đã phát

R04 dùng cùng một biên nóng/lạnh: m=clip(0.06+2.5*EWMA(|e|),0.06,0.50) K.
R08 thử học hai phía riêng cho từng phòng. Mục tiêu là tránh trả cùng một
chi phí dự phòng cho phòng thường dự báo nóng hơn thực tế và phòng thường
lạnh hơn thực tế. Chưa có bằng chứng giảm loss cho candidate này.

## Dự báo và feedback

R01 quan sát nhiệt độ trễ một bước. Sau khi replay lệnh đang có hiệu lực,
controller chọn lệnh mới và dự báo nhiệt độ sau lệnh đó bằng cùng mô hình:

    T_pred = (T_est + g*(Q + G*T_supply + c*T_mass + load)) / (1 + g*(G+c)).

Dự báo được lưu ngay lúc phát lệnh. Ở call k+2, so với reading đến đúng hạn:
e=T_observed-T_pred. Không tính lại dự báo cũ bằng model đã cập nhật outcome.
Chỉ các forecast phát trong comfort mode được dùng. Cảm biến raw không hợp
lệ bị loại trước fallback nhiệt độ; feedback quá hạn cũng bị loại.

Hai scores là s_cold=-e và s_hot=e. Với mỗi phía:

    q_next = clip(q + 0.01*(indicator(score>q_issued)-0.05), 0, 0.44) K
    margin = 0.06 + q.

Đây là projected stochastic gradient của quantile/pinball loss, với mức
quantile0.95. q khởi tạo0.075 K. Trong48feedback hợp lệ đầu mỗi phòng,
controller vẫn dùng margin R04. Sau đó chỉ thay các band occupied thông
thường; giữ nguyên room release, preheat, observer, water và pressure trim.
Tham số được chọn trước benchmark, chưa tối ưu. Sai số thời gian phụ thuộc,
closed loop, actuator bounds và clipping khiến không thể suy ra bảo đảm
90% comfort coverage từ hai mức tail5%.

## Nguồn primary

- Romano, Patterson, Candès (2019), Conformalized Quantile Regression:
  https://arxiv.org/abs/1905.03222. Pinball loss và phân biệt học quantile với
  bước conformal calibration. R08 không triển khai split conformal.
- Gibbs, Candès (2021), Adaptive Conformal Inference Under Distribution Shift:
  https://arxiv.org/abs/2106.00170. Phản hồi coverage online và giới hạn khi
  phân phối thay đổi. R08 không dùng đầy đủ thuật toán ACI.
- Angelopoulos, Candès, Tibshirani (2023), Conformal PID Control:
  https://arxiv.org/abs/2307.16895. Online quantile-gradient là ý tưởng được
  chuyển thể. R08 chỉ dùng buffer có chặn, không nhận toàn bộ bảo đảm paper.

Nguồn được đọc qua bài tác giả/primary record. Implementation có Codex hỗ trợ;
không sao chép source thuật toán. R04/nmindui vẫn là nền kế thừa Apache-2.0.

## Phép thử và điều kiện dừng

So R04/R08 trên đúng5ca DEV-SMALL, mỗi arm8640bước, warmup0. Giữ gate cũ:
mean loss giảm ít nhất0.1%, mọi delta loss<=1e-7, mọi delta weighted comfort
<=1e-6, có margin activation và provenance hợp lệ. Nếu một ca đã vượt gate,
có thể dừng sớm và giữ kết quả âm; khi đó không báo mean toàn suite.
Các ca development đã xem không là holdout. Không chọn hệ số từ Public score.


## Review correction before evaluation

The initial R08 run was interrupted before a paired outcome. Independent review
confirmed the k+2 sensor timing and found two feedback details to correct.
Each forecast now stores validity at issue time and its quantile thresholds.
An update requires valid sensors at issue and outcome, and a normal occupied
service band at issue. The delayed gradient uses the stored threshold; it is
applied to the current bounded parameter. Finite large errors are retained
because the quantile gradient depends on their sign, not their magnitude.
The older M19 notebook is retained as the historical pre-correction snapshot.


## Full DEV-SMALL outcome (r08-full-20261211-02)

- Status: `SUCCEEDED_FULL` (10/10 arms, `steps=8640`, `runtime_wall_s=3292.71`, `source_sha=85a7433735972e4c6e5ff0be250314843c3f9583`, `report_sha256=ceb1920cb4860a03ee32289569fad830f2ec4249a51825a9861f9009c7077b95`). Decision: `KEEP_R04`.
- Mean loss: R04 `0.01131708` vs R08 `0.01131211` (relative reduction `-0.04393%`, below the `0.1%` gate).
- Gates: 3/6 passed (`activation`, `source_and_input_provenance`, `forecast_margin_activation`); 3/6 failed (`relative_mean_loss_reduction`, `per_case_total_loss_regression`, `per_case_comfort_regression`).
- Per-case total loss delta (`R08 - R04`):
  - `fairbanks_1`: `0.042346` -> `0.042383` (`+3.737e-5`, `+0.088%`; `dComf=+7.447e-5`, `dCost=-1.792e-5`, `dCarb=-1.918e-5`).
  - `denver_8`: `0.003657` -> `0.003579` (`-7.844e-5`, `-2.145%`; `dComf=-6.137e-5`, `dCost=-4.596e-6`, `dCarb=-1.247e-5`).
  - `phoenix_8`: `0.001193` -> `0.001193` (`-5.144e-8`, `-0.004%`; `dComf=+1.781e-6`, `dCost=-2.207e-7`, `dCarb=-1.612e-6`).
  - `atlanta_6`: `0.004023` -> `0.004028` (`+5.235e-6`, `+0.130%`; `dComf=+3.225e-6`, `dCost=+2.491e-6`, `dCarb=-4.813e-7`).
  - `singapore_6`: `0.005367` -> `0.005378` (`+1.103e-5`, `+0.205%`; `dComf=+1.042e-5`, `dCost=+3.499e-7`, `dCarb=+2.600e-7`).
- Diagnostic root cause (`reward_components.csv` hourly breakdown):
  1. `06:00-07:00` morning startup non-stationarity: 93% to 101.5% of net comfort regression across the non-Denver scenarios happens in hour `06:00-07:00` because pooled all-day quantile buffers tighten margins for steady-state daytime steps and under-protect morning startup transitions.
  2. Midday energy rebound: weighted energy cost+carbon also increased later in the day in Fairbanks (`09:00-18:00`, thermal-mass payback after softer morning heating), Atlanta (`07:00-13:00`), and Singapore (`08:00-14:00`). Guarding `06:00-07:00` alone on top of R08 is therefore not expected to pass all `KEEP` gates cleanly.
