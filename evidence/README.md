# Kết quả thực nghiệm

L là âm tổng phần thưởng chia cho 8.640 bước. C, E và B lần lượt là phạt tiện nghi, chi phí năng lượng và carbon đã chuẩn hóa, có trọng số. L = C + E + B. Mỗi ca có trọng số bằng nhau. Δ dương nghĩa là ứng viên có mức phạt cao hơn mốc so sánh. Các bảng bên dưới thuộc những đợt chạy riêng.

## R38 · Bản nộp học phần

[Giao thức ban đầu](R38_PROTOCOL.md) · [Số liệu 21 lượt](R38_COMPARISON.json) · [Ca Denver](R38_DENVER.json) · [Điểm Public](R38_KAGGLE.md)

M46 dùng lịch phục hồi buổi sáng. R38 thêm quyết định đóng ca có điều kiện. HOLD giữ cùng điều kiện nhưng thay dự báo Ridge bằng tỷ lệ vùng sưởi tại lúc phát dự báo. Các số dưới đây là mất mát trung bình mỗi bước, càng thấp càng tốt.

| DEV-SMALL | M46 | R38 | HOLD | Số lần dừng sớm R38 / HOLD |
|---|---:|---:|---:|---:|
| Fairbanks | 0,04211282 | 0,04196196 | 0,04196196 | 19 / 19 |
| Denver | 0,00358180 | 0,00358180 | 0,00358031 | 0 / 1 |
| Phoenix | 0,00117912 | 0,00117912 | 0,00117912 | 0 / 0 |
| Atlanta | 0,00400691 | 0,00400691 | 0,00400691 | 0 / 0 |
| Singapore | 0,00534832 | 0,00534832 | 0,00534832 | 0 / 0 |
| **Trung bình** | **0,01124580** | **0,01121562** | **0,01121533** | |

Mỗi chính sách có 15.264 bước có người. Khi so toàn bộ chuỗi lệnh, R38 và HOLD chỉ khác nhau tại Denver. R38 giảm 0,2683% so với M46, đạt cả hai ngưỡng từng ca (ΔL ≤ 10⁻⁷ và ΔC ≤ 10⁻⁶). HOLD giảm 0,2709%. Cả ba đều không dùng lệnh dự phòng do lỗi. Kết quả này đến từ các ca đã dùng trong quá trình nghiên cứu.

**Chất lượng dự báo.** Trên cùng 14.765 mẫu của quỹ đạo R38, MAE của Ridge là 0,013889, của HOLD là 0,007625. Đại lượng dự báo là tỷ lệ vùng có lệnh sưởi. Phép đo này tách biệt với MAE nhiệt độ của R41. Với 105 dự báo được chấm lúc 18:55, Ridge sai phía ngưỡng 0,5 một lần, HOLD không sai lần nào.

**Hai ca bổ sung.** Trên `building_train_8`, Fairbanks và Denver có tổng cộng 6.226 bước có người mỗi chính sách. M46 đạt 0,01172753. R38 và HOLD cùng đạt 0,01169688, giảm 0,2614%. Hai ca này được tính riêng.

<a id="chay-lai"></a>

### Chạy lại một ca

Mỗi lệnh chạy một chính sách trong một tiến trình riêng. Mặc định chỉ thử 288 bước. Để so với số liệu đã công bố, chạy đủ 8.640 bước, chẳng hạn tại Denver.

~~~bash
uv run --frozen --extra dev python -m team_tools.run_r38 --case building_train_2/denver_8 --policy R38 --steps 8640
~~~

Thay `R38` bằng `M46` hoặc `HOLD` để đối chiếu. Dùng `--help` để xem bảy ca. Với lượt đủ bước, `delta_loss` là mất mát mới trừ giá trị đã công bố, `same_actions` cho biết mã băm của chuỗi lệnh có trùng hay không. Lệnh này không ghi đè bảng gốc.

[Kiểm thử số liệu](../tests/test_r38_results.py) tính lại các mức giảm và đối chiếu điều kiện từng ca từ JSON. [Công cụ đo và kiểm tra gốc](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/c6af343/team_tools) dùng log đầy đủ. Đợt gốc dùng lại bảy lượt M46 từ R34 sau khi kiểm tra đầu vào, thời gian, thời tiết và số người. Trường `revision` của các lượt M46 là `null`. Chỉ các tệp tổng hợp được đưa vào kho.

## R41 · Học phần dư nhiệt

Trong [đợt R41](R41_RESULTS.json), dự báo tổ hợp giảm MAE 20,54% và RMSE 2,74% so với cân bằng nhiệt trên cùng 2.502.806 mẫu vùng–bước. Mất mát vòng kín giảm 0,1343% so với PHYS, bản tắt cụm học mới trong cùng kiến trúc. Singapore đóng góp 85,85% tổng mức giảm. Ở Fairbanks và Denver, mã băm hành động R41 và PHYS trùng nhau.

[Kiểm tra ở Phoenix](R41_PHOENIX.json) và [sáu lượt tách thành phần làm mát](R41_COOLING.json) là phân tích sau khi xem kết quả. [Giao thức](R41_PROTOCOL.md) · [Mã và log tổng hợp gốc](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/c204160) · [Phiên bản Kaggle 382450228](https://www.kaggle.com/code/dxngcm/team3-r41-online-thermal-mpc?scriptVersionId=382450228).

Để kiểm tra log gốc R41, dùng mã tại [c204160](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/c204160) và chạy `python -m team_tools.audit_thermal41 --runs <thư_mục_log_R41>` trong môi trường đã cài. Công cụ kiểm tra cả những tệp đã được lưu trữ sau R41. Dùng mã hiện tại cho log cũ sẽ gây lỗi mã băm.

## R42 · Chọn lệnh theo độ tin cậy

[Giao thức](R42_PROTOCOL.md) · [Biên bản 20 lượt](R42_RESULTS.json) · [Mã kiểm tra](../team_tools/audit_r42.py)

Đợt chạy tại f483e13 có 172.800 bước, gồm 15.264 bước có người cho mỗi chính sách. Không có bước dự phòng. Mỗi ca R42 có 8.638 nhãn trễ hợp lệ.

| Khí hậu | R04 | M50 | R41 | R42 | ΔL so M50 × 10⁶ | ΔC so M50 × 10⁶ |
|---|---:|---:|---:|---:|---:|---:|
| Fairbanks | 0,0423460517 | 0,0419624911 | 0,0419624911 | 0,0419624911 | 0 | 0 |
| Denver | 0,0036570168 | 0,0035708506 | 0,0035740990 | 0,0035738852 | +3,0346 | −0,0616 |
| Phoenix | 0,0011926619 | 0,0011812851 | 0,0011833125 | 0,0011832795 | +1,9944 | −0,8847 |
| Atlanta | 0,0040225501 | 0,0040008022 | 0,0040003193 | 0,0040008022 | 0 | 0 |
| Singapore | 0,0053671235 | 0,0053401582 | 0,0053401582 | 0,0053401582 | 0 | 0 |
| Trung bình | 0,0113170808 | 0,0112111174 | 0,0112120760 | 0,0112121232 | | |

**Quyết định** · Dừng R42, không gửi chấm. Mất mát trung bình giảm 0,9274% so với R04 nhưng tăng 0,00897% so với M50 và 0,00042% so với R41. Denver và Phoenix vượt giới hạn ΔL so với M50. Tại Phoenix, ΔC so với R04 bằng +1,671 × 10⁻⁶, vượt ngưỡng 10⁻⁶. So riêng với R41, Atlanta tăng 0,483 × 10⁻⁶ về mất mát.

### Bộ chọn lệnh đã làm gì?

- Tại Denver, R42 giữ AHU chạy ở 72/84 lần cân nhắc cuối ca. Tại Phoenix, con số này là 111/112. So với M50, phạt tiện nghi giảm ở cả hai ca nhưng mức tăng phạt chi phí và carbon lớn hơn.
- Tại Atlanta, R42 từ chối cả tám đề xuất hoãn làm mát và cho chuỗi hành động trùng M50. Nguyên nhân ở tầng mã là `_accept` trong `trust_decision.py` kiểm tra phủ quyết theo mục tiêu ramp 1 bước tại `t = 0` thay vì tiện nghi tại giờ mở cửa như rollout nhiều bước của R41. Trên quỹ đạo riêng, R41 hoãn 38 lượt AHU. Sau khi bắt đầu làm mát, bộ lập lịch không còn đề xuất hoãn cho cùng AHU trong lần khởi động đó. Vì vậy, 38 và 8 thuộc hai chuỗi quyết định khác nhau.
- Tại Fairbanks và Singapore, không có hai lệnh khác nhau cần phân xử. Mã băm hành động của R42, R41 và M50 trùng nhau theo từng ca.

Điểm dự báo một bước giúp đặt trọng số tin cậy, trong khi mục tiêu điều khiển tích lũy trong 30 ngày. Kết quả cho thấy lợi ích của mô hình dự báo R41 chưa chuyển thành lợi ích bổ sung của bộ chọn lệnh. So sánh R42 với R41 đo tác động chung của trọng số, kiểm tra rủi ro và phương án dự phòng. Chưa tách riêng hiệu ứng của trọng số.

### Tái lập đợt R42

Dùng một bản sao Git sạch, môi trường Python 3.12 đã cài theo README và thư mục kết quả mới. Bốn tiến trình chạy song song, mỗi tiến trình mô phỏng một ca. Công cụ từ chối ghi đè log đã có.

```bash
uv run --frozen --extra dev python -B team_tools/batch_thermal41.py r42 8640 4 \
  R42-1 R41-1 M50-1 R04-1 R42-2 R41-2 M50-2 R04-2 \
  R42-3 R41-3 M50-3 R04-3 R42-0 R41-0 M50-0 R04-0 \
  R42-4 R41-4 M50-4 R04-4
uv run --frozen --extra dev python -m team_tools.audit_r42
```

Mỗi lượt có thư mục riêng dưới `artifacts/thermal41/runs/r42/`. Khi chạy lại, đối chiếu giá trị và lệnh điều khiển. Mã commit, thời gian và mã băm của biên bản chứa các trường này có thể thay đổi. Kho lưu kết quả tổng hợp, không kèm log thô.

## R30/M50 · So sánh lịch sử tại 827b099

| Mốc | Mean loss | Mức giảm của R30 so với mốc |
|---|---:|---:|
| R04 | 0,0113176054 | 0,9409% |
| R20 | 0,0112864108 | 0,6671% |
| R26C | 0,0112457588 | 0,3080% |
| R28C | 0,0112233949 | 0,1094% |
| R30 | 0,0112111189 | — |

| Ca | Giảm so R20 | Δcomfort so R20 × 10⁶ | Giảm so R28C |
|---|---:|---:|---:|
| Fairbanks | 0,8323% | −87,268 | −0,00127% |
| Denver | 0,3375% | +0,138 | 1,7043% |
| Phoenix | −0,1773% | +2,223 | 0% |
| Atlanta | 0,1525% | −1,457 | 0% |
| Singapore | 0,1527% | −4,703 | 0% |

[Đối chứng](R30_COMPARISON.json) tại 827b099 gồm 25 lượt, 216.000 bước, tổng thời gian thực 3.588,078 giây và tổng CPU 13.437,047 giây. [Phân tích theo ngày](R30_PHASES.json) dùng 29 ngày đủ bước mỗi ca. Riêng Denver, lợi ích tích lũy so R28C giảm từ 0,53489 xuống 0,00187 khi bỏ ngày tốt nhất. Chỉ dùng DEV đã quan sát, chưa kiểm tra khả năng tổng quát hóa.

Để xét tiếp, mean loss phải giảm ít nhất 0,1% so với cả R04 và R20, không tăng so R26C và R28C. Từng ca so mỗi mốc phải có Δloss ≤ 10⁻⁷ và Δcomfort ≤ 10⁻⁶, cơ chế bảo vệ phải kích hoạt trên tập, không có fallback. Phoenix vượt ngưỡng comfort so R04, R20 và R26C. Fairbanks vượt ngưỡng loss so R28C. Vì vậy quyết định là KEEP_R04.

[Đợt R01/R04](R04_VERIFIED_RESULTS.json) và [đợt R04/R05](R05_RESULTS.json) là hai phép đo riêng. [R27](R27_COMPARISON.json) dùng đối chiếu hash các chuỗi reward lịch sử. NOT_RUN trong [manifest M50](M50.manifest.json) phản ánh lúc đóng gói trước đối chứng, không phải kết quả đánh giá Kaggle. Các tệp tổng hợp không chứa log thô và không thay cho một lần audit độc lập.

Trong biên bản R27 và R30, SHA-256 của cấu hình khớp với nội dung dùng xuống dòng CRLF. Cùng cấu hình trong bản Git dùng LF nên mã băm tệp khác. Kiểm thử đối chiếu riêng 10 cặp mã băm thành phần phần thưởng R04 và R20 của hai đợt lịch sử.
