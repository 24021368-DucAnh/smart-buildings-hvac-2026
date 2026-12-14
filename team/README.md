# Đọc mã R38 từ một quyết định cuối ca

[Notebook nộp học phần](../notebook/Team3_R38_HourlyHeat.ipynb) · [Mã Python](research/nmindui_20261209/) · [Kết quả](../evidence/README.md)

## Điều gì khiến hệ thống dừng lúc 18:55?

Khi ca kết thúc lúc 19:00, bộ điều khiển xét hai dự báo phát lúc 17:50 và 17:55. Mỗi dự báo mô tả một giờ kể từ lúc phát. Hai giá trị đều phải lớn hơn 0,5. R27 còn kiểm tra nhịp 5 phút, lịch phục vụ và cờ chuyển chế độ. Nếu đủ điều kiện, bộ điều khiển ngừng cấp khí ở bước cuối. Các lệnh van và bơm vẫn đi qua bộ mã hóa chung.

~~~mermaid
flowchart TD
    A[Quan sát trễ và lệnh đã thực hiện] --> B[Ước lượng nhiệt độ từng vùng]
    B --> C[R38 cập nhật Ridge với nhãn đủ 12 bước]
    C --> D{Đủ hai dự báo và đúng bước cuối ca?}
    D -->|Có, cả hai vượt 0,5| E[R27 ngừng phục vụ]
    D -->|Không| F[Điều khiển theo lịch và dải nhiệt]
    F --> G[R26C xét lịch sưởi buổi sáng]
    G --> H[R04 hạ áp và mở bù van gió]
    H --> I[Mã hóa lệnh AHU, VAV và bơm]
    E --> I
    I --> A
~~~

**Ví dụ Denver.** Ngày 01/12/2023 trong mô phỏng, Ridge dự báo 0,4769 và 0,4770. HOLD cho 0,5059 ở cả hai lần. R38 giữ 9 AHU chạy, HOLD tắt cả 9. Lúc quyết định, hệ thống vẫn quan sát thấy 16 người. Số 0 trong log lúc 19:00 xuất hiện sau khi phát lệnh. [Dữ liệu theo bước](../evidence/R38_DENVER.json).

## Ridge học từ đâu?

[HeatForecaster.observe](research/nmindui_20261209/heat_forecast.py#L23-L48) tính nhãn từ lệnh đã thực hiện. Với $Z$ vùng và công suất sưởi mô hình $Q_{i,t}$, ta có

$$
h_t = \frac{1}{Z}\sum_{i=1}^{Z}\mathbf{1}[Q_{i,t}>1\,\mathrm{W}],
\qquad y_t=\frac{1}{12}\sum_{j=1}^{12}h_{t+j}.
$$

Sáu đầu vào gồm hệ số chặn, $h_t$, mức thay đổi sau 5 phút, công suất sưởi trung bình mỗi vùng chia cho 5 kW, tỷ lệ vùng lạnh và số người toàn nhà chia cho số vùng. Hai tỷ số công suất và số người được chặn trên ở 1.

Với mẫu $x,y$ vừa đủ nhãn, Ridge đệ quy bắt đầu từ $P=I$ và $\theta=0$ rồi cập nhật

$$
u=Px,\quad K=\frac{u}{1+x^\top u},\quad
\theta\leftarrow\theta+K(y-x^\top\theta),\quad P\leftarrow P-Ku^\top.
$$

Mô hình chấm dự báo đã lưu trước khi học. Bộ điều khiển chỉ xét dự báo phát sau ít nhất 60 nhãn. Khi đứt nhịp, hàng đợi bị xóa và các hệ số được giữ lại. Khi bắt đầu lượt mô phỏng mới, `reset()` xóa cả hai. [Kiểm thử so với nghiệm Ridge trực tiếp](../tests/test_heat_forecast.py).

## Ánh xạ notebook và mã Python

Chỉ đếm ô mã, bỏ qua tiêu đề và giấy phép. Đọc ô 11 để tìm phần học máy, ô 9 để xem cách hệ thống phục hồi nhiệt buổi sáng.

| Ô | Mã nguồn | Nhiệm vụ |
|---:|---|---|
| 1 | `bootstrap` | Xác định thư mục dữ liệu cuộc thi |
| 2 | [nmindui_original.py](research/nmindui_20261209/nmindui_original.py#L494-L575) | `get_action` và `_decide` nối cảm biến với lệnh |
| 3 | [policy.py](research/nmindui_20261209/policy.py) | R01 xóa lệnh cũ khi đặt lại |
| 4 | [pressure_trim.py](research/nmindui_20261209/pressure_trim.py#L15-L42) | R04 hạ áp, bù độ mở van VAV |
| 5 | [earned_margin.py](research/nmindui_20261209/earned_margin.py#L31-L55) | R20 nới biên theo nhiệt độ |
| 6 | [closing_step.py](research/nmindui_20261209/closing_step.py#L22-L46) | R27 kiểm tra bước cuối ca |
| 7 | [economic_horizon.py](research/nmindui_20261209/economic_horizon.py#L44-L133) | R22 cung cấp hàm dự báo và chi phí, CEM tắt |
| 8 | [deadline_start.py](research/nmindui_20261209/deadline_start.py#L23-L36) | R24 dành 15 phút dự phòng |
| 9 | [recovery_mpc.py](research/nmindui_20261209/recovery_mpc.py#L23-L130) | R26C so sánh các lịch sưởi trên hai kịch bản tải |
| 10 | [service_cycle.py](research/nmindui_20261209/service_cycle.py) | R28C ghép R26C với R27 |
| 11 | [heat_forecast.py](research/nmindui_20261209/heat_forecast.py#L51-L90) | R38 dùng dự báo trễ để bật kiểm tra cuối ca |
| 12 | `official-server` | Kaggle gọi `SubmissionPolicy` kế thừa `Team3HeatForecastPolicy` |

## Các hướng nghiên cứu khác

[PI](policy/zone_controller.py) và [Ridge ngoại tuyến](../team_tools/forecast.py) thuộc giai đoạn khảo sát. [M46](../research_notebooks/Team3_R26_M46_20261212.ipynb) là mốc so sánh trực tiếp của R38. [M50](../research_notebooks/Team3_R30_M50_20261212.ipynb) bổ sung bảo vệ vùng theo lịch sử sưởi. Từ M50, [R41](research/nmindui_20261209/conformal_thermal_mpc.py) học phần dư nhiệt và phân vị sai số, [R42](research/nmindui_20261209/trust_decision.py) dùng độ tin cậy để chọn lệnh. Hai cơ chế này nằm ngoài R38.

**Giới hạn đã biết.** Khi mất số đo nhiệt độ, R38 xóa hàng đợi dự báo nhưng R20 có thể tiếp tục nới biên bằng nhiệt độ thay thế từ lớp nền. R42 đếm nhãn hợp lệ mà chưa kiểm tra mọi khoảng nhảy của đồng hồ. Nhóm giữ nguyên mã các phiên bản đã đo để đối chiếu với notebook.
