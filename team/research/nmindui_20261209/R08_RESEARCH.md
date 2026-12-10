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
