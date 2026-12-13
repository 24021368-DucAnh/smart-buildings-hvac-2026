# Học trực tuyến và quyết định đóng ca

## Nếu thầy hỏi “các em học gì hay chỉ viết if?”

Trong nhánh nghiên cứu này, nhóm học từ kết quả của những lệnh đã phát. Ví dụ, lúc 17:55, nhóm muốn dự báo trong một giờ tới, trung bình có bao nhiêu phần trăm vùng được lệnh sưởi lại theo mô hình. Đến 18:55 mới có đủ 12 mẫu để chấm dự báo. Sai số ấy cập nhật tham số cho lần sau. Phần kiểm tra còn đúng 5 phút là luật. Ngưỡng 0,5 cũng do nhóm đặt. Mô hình học mối quan hệ giữa trạng thái hiện tại và nhu cầu sưởi tiếp theo.

M46 là nền để so sánh. R38 nối dự báo với hành động. R39 và R40 được đánh giá bằng cách phát lại dữ liệu M46. Riêng R40 có thêm một ca chạy vòng kín để kiểm tra quyết định sát ngưỡng. Đừng gán kết quả của R40 cho notebook R38 hoặc M46.

## 1. Học từ đâu?

Gọi $Q_{i,t}$ là công suất sưởi lại theo mô hình của lệnh đang có tác dụng ở vùng $i$, đơn vị W. Với $Z$ vùng, tỷ lệ đang sưởi và nhãn một giờ là

$$h_t=Z^{-1}\sum_{i=1}^{Z}\mathbf{1}[Q_{i,t}>1\ \mathrm{W}],\qquad
y_t=\frac{1}{12}\sum_{j=1}^{12}h_{t+j}.$$

Ví dụ minh họa, 10 vùng có 6 vùng đang sưởi thì $h_t=0{,}6$. Nếu 6 bước sau có 6 vùng sưởi, 6 bước còn lại có 4 vùng sưởi thì $y_t=0{,}5$. Giữ nguyên dự báo 0,6, sai số tuyệt đối 0,1. Dự báo 0,52 có sai số 0,02. Cả hai vẫn lớn hơn 0,5. Đó là một trường hợp dự báo tốt lên nhưng đề xuất đóng ca giống nhau.

Nhãn phụ thuộc vào chính bộ điều khiển, không đo trực tiếp nhu cầu nhiệt chưa được đáp ứng hay xác suất người trong phòng thấy lạnh. Không có nhãn người ở từng phòng. Không được dùng các dự báo chồng lấn như các phép thử độc lập.

## 2. R38 học sáu hệ số thế nào?

Đầu vào gồm hệ số chặn, $h_t$, thay đổi của $h_t$ sau 5 phút, công suất trung bình mỗi vùng tính bằng kW chia cho 5 và chặn trên ở 1, tỷ lệ vùng có nhiệt độ ước lượng dưới cận tiện nghi, số người toàn nhà chia cho số vùng và chặn trên ở 1.

Với $P_0=I$ và $\theta_0=0$, tại thời điểm $t$ dùng $x=x_{t-12}$, $y=y_{t-12}$ vừa đủ nhãn. Chấm dự báo đã lưu trước khi học. Công thức cập nhật Ridge đệ quy là

$$u=Px,\quad K=\frac{u}{1+x^\top u},\quad
\theta\leftarrow\theta+K(y-x^\top\theta),\quad
P\leftarrow P-Ku^\top.$$

$P$ là nghịch đảo của $I+\sum xx^\top$. Công thức trên cập nhật nghịch đảo khi thêm một mẫu. Nghiệm tương ứng tối thiểu hóa tổng bình phương sai số cộng $\|\theta\|_2^2$, phạt cả hệ số chặn. Dự báo mới là $x_t^\top\theta$ chặn trong [0, 1]. Chỉ dùng dự báo được phát khi đã có ít nhất 60 nhãn. Mỗi khoảng gián đoạn làm mất hàng đợi, mỗi episode đặt lại cả mô hình.

R38 xét hai dự báo đã phát trước một giờ. Đến giờ quyết định, cả hai cửa sổ đã kết thúc. Thông tin quá khứ đó giúp xác nhận nhu cầu sưởi kéo dài. Phản biện hợp lý là lúc này có thể dùng trực tiếp số đo gần nhất hoặc trung bình vừa quan sát. HOLD trong thí nghiệm chỉ dùng tỷ lệ tại lúc phát dự báo. So sánh này chưa bao quát mọi luật đơn giản.

## 3. Vì sao chuyển sang R39 và R40?

Nếu tỷ lệ đứng yên suốt một giờ, giữ nguyên đã đúng. R39 học phần còn thiếu $y_t-h_t$. Sáu đầu vào phản ánh thay đổi tỷ lệ sau 1, 3, 6 và 12 bước, thay đổi công suất và tỷ lệ vùng lạnh. Khi cả sáu bằng 0, dự báo quay về $h_t$. Giờ đầu và thời gian còn lại có hai bộ hệ số riêng.

R40 theo dõi hai chuyên gia là giữ nguyên và R39. Với mỗi ngữ cảnh $c$, mỗi chuyên gia $j$ có tổng sai số tuyệt đối $E_{c,j}$. Khi nhãn về, cập nhật đúng ngữ cảnh lúc phát dự báo. Trọng số và dự báo là

$$w_{c,j}=\frac{\exp(-10E_{c,j})}{\sum_k\exp(-10E_{c,k})},\qquad
\hat y_t=\sum_j w_{c,j}\hat y_{t,j}.$$

Hai chuyên gia ban đầu có trọng số bằng nhau. Nếu tổng sai số của R39 thấp hơn 0,1, tỷ số trọng số R39 so với giữ nguyên là $e^1$, tức R39 nhận khoảng 73,1%. Có bốn ngữ cảnh kết hợp giờ đầu hoặc sau đó với $h_t>0{,}5$ hoặc không. Bản dùng chung trọng số giúp tách tác dụng của việc phân ngữ cảnh.

## 4. Bằng chứng trên cùng quỹ đạo M46

Mỗi hàng dùng đúng 14.765 dự báo hợp lệ của 5 ca. Đơn vị là tỷ lệ vùng, từ 0 đến 1.

| Phương pháp | MAE | RMSE | Số lần đề xuất cuối ca khác giữ nguyên |
|---|---:|---:|---:|
| Giữ nguyên | 0,007646 | 0,028018 | 0 |
| R38 | 0,014024 | 0,035489 | 1 |
| R39 | 0,008426 | 0,030429 | 0 |
| R40 chung | 0,006923 | 0,026481 | 0 |
| R40 theo ngữ cảnh | 0,006795 | 0,026852 | 0 |

R40 theo ngữ cảnh giảm MAE 11,14% và RMSE 4,16% so với giữ nguyên. Bản dùng chung có RMSE thấp hơn. MAE tốt hơn ở Denver và Phoenix, kém ở Fairbanks, bằng ở Atlanta và Singapore. Với 5.906 mẫu trên hai ca train_8, MAE chỉ giảm 0,33%, RMSE giảm 1,98%. Riêng 42 mẫu kết thúc lúc 18:55 ở hai ca này, MAE tăng 0,65%. Đã xem bảy ca khi phát triển. Xem [số liệu](R40_FORECAST.json) và [quy tắc kiểm tra tiếp](R40_EXTENSION.md).

## 5. Mở mã ở đâu khi bị hỏi sâu?

- [R38](../team/research/nmindui_20261209/heat_forecast.py) có HeatForecaster.observe và Team3HeatForecastPolicy._targets. [R27](../team/research/nmindui_20261209/closing_step.py) xác nhận nhịp thời gian và lịch.
- [R39 và R40](../team_tools/residual_heat.py) có ResidualHeat.step, HeatExperts.step và replay. [Kiểm thử](../tests/test_residual_heat.py) tính lại nghiệm theo lô và trọng số từ lịch sử.
- [Kiểm thử R38](../tests/test_heat_forecast.py) thay tương lai và so nghiệm theo lô. [Kiểm tra notebook](../tests/test_hourly_notebook.py) dùng máy chủ giả để so hành động. Kaggle mới kiểm tra được máy chủ thật.

Nguồn nền, giấy phép và trách nhiệm nhóm xem [SOURCES.md](../SOURCES.md) và [CONTRIBUTIONS.md](../CONTRIBUTIONS.md). Codex hỗ trợ đề xuất, viết mã, kiểm thử, chạy thử, đóng gói và phân tích. Đây là tài liệu ôn tập, không phải lời tự khai của từng thành viên.

## 6. Tác động trong vòng điều khiển

Trên DEV-SMALL, M46 đạt 0,01124580. R38 đạt 0,01121562, giảm 0,2683%. HOLD dùng cùng điều kiện và thay dự báo bằng tỷ lệ tại thời điểm phát, đạt 0,01121533, giảm 0,2709%. Hạ mất mát so với M46 là kết quả của cả phương án. Khi so trực tiếp, R38 có mất mát cao hơn HOLD 0,00266%.

Ở Fairbanks, R38 và HOLD dừng sớm 19 lần, chuỗi hành động trùng mã băm. Tại Denver, một lần R38 dự báo 0,4770, HOLD dự báo 0,5059. HOLD cho phép dừng và mất mát tại Denver giảm từ 0,00358180 xuống 0,00358031. Đây là một trường hợp, chưa đủ để xếp hạng hai cách cho mọi khí hậu. Các ca còn lại của DEV không đổi.

Hai ca bổ sung trên train_8 phải đọc riêng. M46 đạt 0,01172753, R38 đạt 0,01169688, giảm 0,2614%. Fairbanks_8 dừng 20 lần. Denver_6 không dừng.

Mỗi phương án có 15.264 bước có người trong 5 ca và 6.226 bước có người trong hai ca bổ sung, không ghi nhận bước dự phòng do lỗi. R38 đạt ngưỡng từng ca khi so với M46. R38 và HOLD có chuỗi hành động trùng ở 6/7 ca. Duy nhất Denver_8 khác. Tránh dùng 0,2683% như ước lượng lợi ích riêng của Ridge.

Đọc [bảng chi tiết](R38_COMPARISON.json) và [ghi nhận Kaggle](R38_KAGGLE.md). Chênh lệch giữa các bảng dự báo là do bảng R38_COMPARISON dùng quỹ đạo R38, còn bảng R40_FORECAST giữ quỹ đạo M46 cho mọi mô hình.

### Ca tự tính khi vấn đáp

Tại Denver_8 ngày 01/12/2023 trong mô phỏng, lúc 17:55 có 43/85 vùng sưởi. Giữ nguyên cho dự báo 0,505882. Ridge dự báo 0,476998. Trung bình một giờ sau đúng bằng 0,505882. Ở lần trước đó, dự báo Ridge là 0,476911 và HOLD là 0,505882. Vì cả hai dự báo của HOLD đều vượt 0,5, bộ điều khiển cho phép dừng lúc 18:55. Tại thời điểm ra lệnh, quan sát vẫn báo 16 người. Log sau khi áp lệnh ghi 0 người lúc 19:00. Không dùng số 0 tương lai để ra quyết định.

| Thời điểm ghi sau bước | AHU bật R38 | AHU bật HOLD | Mất mát bước R38 | Mất mát bước HOLD |
|---|---:|---:|---:|---:|
| 01/12 lúc 18:55 | 9 | 9 | 0,014368 | 0,014368 |
| 01/12 lúc 19:00 | 9 | 0 | 0,014881 | 0,000052 |
| 04/12 lúc 05:20 | 9 | 0 | 0,063633 | 0,006671 |

Hai thời điểm sau là hai hàng duy nhất khác **số AHU bật** trong 8.640 bước. Chỉ một lần cổng đóng ca chọn khác nhau. Sau đó quỹ đạo có thể tiếp tục khác, kể cả khi không còn xét đóng ca. Không cộng hai hàng rồi coi là lợi ích toàn tháng. Chênh lệch cả ca lấy từ đủ 8.640 phần thưởng. Đối chiếu [trích xuất](R38_DENVER.json) theo chỉ số bắt đầu từ 0.

## 7. Cách tái lập ở thư mục gốc nhánh nghiên cứu

Dùng môi trường của [README](../README.md), chạy lần lượt trong thư mục kết quả mới. Mỗi lệnh mô phỏng có thể mất nhiều thời gian. Không chạy đồng thời hai lệnh mô phỏng. Các tệp trong artifacts bị Git bỏ qua.

~~~bash
python -m team_tools.package_hourly
python -m pytest -q tests/test_heat_forecast.py tests/test_hourly_notebook.py tests/test_residual_heat.py tests/test_closing_step.py tests/test_m50_release.py
PYTHONPATH=. python team_tools/batch_hourly.py dev 8640 4 M46-0 M46-1 M46-2 M46-3 M46-4 M46-5 M46-6
PYTHONPATH=. python team_tools/batch_hourly.py dev 8640 4 R38-0 R38-1 R38-2 R38-3 R38-4 R38-5 R38-6
PYTHONPATH=. python team_tools/batch_hourly.py dev 8640 4 HOLD-0 HOLD-1 HOLD-2 HOLD-3 HOLD-4 HOLD-5 HOLD-6
python -m team_tools.audit_hourly --hold --output artifacts/hourly/paired.json
python -m team_tools.capture_heat --batch 0 1 2 3 4 5 6
python -m team_tools.residual_heat artifacts/hourly/extended artifacts/hourly/forecast.json --experts
python -m team_tools.capture_heat --batch 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29
python -m team_tools.capture_heat --report artifacts/hourly/extra.json
~~~

Lượt gốc tận dụng bảy log M46 từ nghiên cứu R34 ở 006641e, có kiểm tra mã băm đầu vào, mã nguồn và log. Các lệnh trên tạo lại M46 ở nhánh này. So sánh hành động và số liệu, vì thời gian chạy, mã commit và mã băm biên bản thay đổi giữa hai lượt. Đây là thí nghiệm của nhánh nghiên cứu, tách khỏi đợt 25 lượt của báo cáo.

## 8. Khi dự báo vừa vượt ngưỡng

Sau khi thấy hai phiếu khác trên quỹ đạo M46, nhóm chọn riêng building_train_7/fairbanks_7 và chạy lại bốn phiên bản từ đầu. Mỗi lượt có 8.640 bước, 3.098 bước có người, không có bước dự phòng. Đây là ca chọn sau khi xem dữ liệu, tách khỏi DEV-SMALL.

| Phiên bản | Mất mát | Phạt tiện nghi × 10⁶ | Số lần dừng sớm |
|---|---:|---:|---:|
| M46 | 0,007068926 | 7,5364 | 0 |
| HOLD | 0,007060319 | 7,7536 | 6 |
| R38 | 0,007060319 | 7,7536 | 6 |
| R40 | 0,007064758 | 7,5237 | 7 |

Ở bước 7.355 theo bộ đếm controller, R40 cho 0,51496 trong khi HOLD cho đúng 0,5. Điều kiện là lớn hơn 0,5. Khi chạy vòng kín, số AHU bật chỉ khác giữa R40 và HOLD tại một thời điểm ghi log, 19:00 ngày 05/10/2023. R38 và HOLD có cùng mã băm hành động.

R40 giảm mất mát 0,0590% so với M46 nhưng tăng 0,0629% so với HOLD. So với HOLD, mức phạt tiện nghi giảm 0,230 × 10⁻⁶. Hai phần chi phí và carbon tăng lần lượt 1,076 và 3,593 × 10⁻⁶, khiến tổng tăng 4,439 × 10⁻⁶. Dự báo đã thay đổi quyết định. Trên ca này, dùng mô hình phức tạp hơn không đem lại tổng mất mát thấp hơn cách giữ nguyên.

Xem [giao thức](R40_CONTROL_PROTOCOL.md) và [kết quả](R40_BOUNDARY.json). Sau khi thu quỹ đạo M46, chạy lần lượt `python -m team_tools.heat_trial M46`, thay M46 bằng HOLD, R38, R40 rồi chạy `python -m team_tools.heat_trial audit` trong thư mục kết quả mới.

## 9. R40 có giữ được lợi thế trên 23 cặp còn lại?

Theo [giao thức](R40_EXTENSION.md), cố định mô hình rồi phát lại 23 quỹ đạo M46, mỗi quỹ đạo 8.640 bước. Có tổng cộng 72.422 bước có người. Đây là những cặp tòa nhà và thời tiết còn lại trong tập huấn luyện, có thể trùng tòa nhà hoặc khí hậu với bảy ca trước. Kết quả tách riêng theo [từng cặp](R40_EXTENSION_RESULTS.json).

| Phạm vi | Số dự báo | MAE giữ nguyên | MAE R40 | RMSE giữ nguyên | RMSE R40 |
|---|---:|---:|---:|---:|---:|
| Toàn bộ | 67.919 | 0,008776 | 0,007416 | 0,027105 | 0,024174 |
| Kết thúc đúng 18:55 | 483 | 0,003111 | 0,003216 | 0,008772 | 0,008866 |

R40 theo ngữ cảnh giảm MAE 15,49% và RMSE 10,81% trên toàn bộ dự báo. Theo MAE, 12 ca tốt hơn, 10 ca bằng và một ca kém hơn (building_train_2/fairbanks_2). Theo RMSE, 13 ca tốt hơn và 10 ca bằng. Bản dùng chung trọng số có RMSE gộp thấp hơn R40 theo ngữ cảnh, đạt 0,024026.

Riêng lúc 18:55, MAE tăng 3,38% và RMSE tăng 1,07%. Khi kiểm tra cả hai dự báo liên tiếp, chỉ 3/483 phiếu đổi so với giữ nguyên. Một phiếu tại building_train_1/atlanta_2 chuyển từ có sang không và hai phiếu tại building_train_7/fairbanks_7 chuyển từ không sang có. Phát lại giữ nguyên hành động M46, nên số phiếu khác trong phép này có thể khác số lệnh thực tế ở mục 8.

**Bài học khi vấn đáp.** Hàm mục tiêu học dự báo chấm cả ngày. Bộ điều khiển chỉ dùng dự báo ở sát giờ đóng cửa và chỉ đổi quyết định khi vượt ngưỡng. Vì thế, cần báo sai số tại thời điểm ra quyết định và kiểm tra lại trong vòng kín, kể cả khi MAE gộp giảm.
