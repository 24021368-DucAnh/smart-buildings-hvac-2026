# R41 | Phần nào học được, phần nào do nhóm đặt?

## Câu trả lời ngắn khi vấn đáp

Bộ cân bằng nhiệt kế thừa đã tự cập nhật tải và độ nhạy của vùng. Phần mới học sai số còn lại của dự báo nhiệt độ. Mỗi vùng có sáu hệ số riêng. Khi cảm biến trả về số đo tiếp theo, bộ học chấm dự báo cũ trước rồi mới cập nhật hệ số. Nó cũng học xem trong điều kiện hiện tại, nên tin dự báo vật lý hay bản đã hiệu chỉnh hơn. Bộ lập kế hoạch dùng dự báo để thử hoãn làm mát hoặc tắt một cụm xử lý không khí vào cuối ca. Quy tắc cho phép hoãn và giới hạn tiện nghi vẫn do người thiết kế đặt.

Để phân biệt hai đóng góp, nhóm dùng hai phép đo. Trên cùng luồng quan sát, sai số nhiệt độ trả lời câu hỏi dự báo. Khi đóng vòng qua mô phỏng, so R41 với PHYS cho biết tác động của cả cụm học mới lên điều khiển. So với M46 còn bao gồm nhiều thay đổi về chính sách và kiến trúc.

## Từ cảm biến đến nhãn

Trong [lớp nền](../team/research/nmindui_20261209/nmindui_original.py), lệnh cũ hơn được dùng để hiệu chỉnh mô hình. Lệnh đang có tác dụng giúp ước lượng số đo kế tiếp $p_t$. Với số đo hiện tại $T_t$, mục tiêu của mô hình bổ sung là $y_t=T_{t+1}-p_t$ tính bằng K. Tại thời điểm $t$, chưa có $y_t$. Bộ học lưu dự báo, đặc trưng và ngữ cảnh tới khi số đo mới về. Mỗi lần bắt đầu một ca mô phỏng, mọi tham số học lại từ đầu.

Xem [mã R41](../team/research/nmindui_20261209/conformal_thermal_mpc.py), các hàm build_features, observe_and_stage và predict_residual. Sáu đầu vào gồm hằng số 1, biến thiên nhiệt độ dự kiến, chênh lệch ngoài trời chia 15, chênh lệch với nhiệt độ lân cận chia 5, tỷ lệ lưu lượng và chỉ báo công suất sưởi lại theo mô hình vượt 1 W. Ba hiệu nhiệt độ sau khi quy đổi được chặn trong [−2, 2]. Tỷ lệ lưu lượng nằm trong [0, 1].

## Cập nhật như thế nào?

1. **Hồi quy đệ quy có trọng số Huber.** Với $e=y-x^\top\theta$, đặt $w=\min(1,0{,}08/|e|)$ và lấy $w=1$ nếu sai số bằng 0. Trước khi cập nhật, chia $P$ cho 0,998 khi phần tử lớn nhất trên đường chéo còn dưới 25. Đặt $u=Px$, $K=u/(1/w+x^\top u)$. Cập nhật $\theta\leftarrow\theta+Ke$ và $P\leftarrow P-Ku^\top$. Hệ số bị chặn trong [−1,5, 1,5], phần hiệu chỉnh dự báo tối đa 0,6 K mỗi chiều. Đây là ước lượng đệ quy có trọng số phụ thuộc sai số.
2. **Chọn mức tin cậy bằng Hedge.** Mỗi vùng có hai ngữ cảnh, phân theo $|p_t-T_t|>0{,}08$ K. Với mỗi chuyên gia, cập nhật $E\leftarrow0{,}985E+\min(|e|,0{,}5)$ trong ngữ cảnh đã lưu. Trọng số của dự báo đã hiệu chỉnh là $a=1/(1+\exp(12(E_{\rm RLS}-E_{\rm phys})))$ với đối số hàm mũ bị chặn ở ±30. Sau 48 chuyển tiếp, dự báo tổ hợp bằng dự báo vật lý cộng $a$ lần phần hiệu chỉnh.
3. **Ước lượng độ bất định.** Với sai số có dấu của tổ hợp $r$, biên trên tăng 0,0135 K khi $r>q^+$, giảm 0,0015 K trong trường hợp còn lại. Biên dưới dùng $-r$. Hai biên được chặn từ 0,015 đến 0,45 K. Đây là cập nhật phân vị theo mất mát pinball. Tên lớp có chữ “Conformal”, nhưng thuật toán không bảo đảm độ phủ hữu hạn mẫu. Hai mục tiêu 90% một phía cũng không đồng nghĩa với khoảng 90% hai phía.

**Ví dụ minh họa.** Dự báo vật lý 294,00 K, phần hiệu chỉnh +0,20 K và trọng số 0,75 cho dự báo 294,15 K. Nếu số đo tiếp theo là 294,16 K, nhãn phần dư bằng +0,16 K. Sai số tuyệt đối của vật lý, hồi quy và tổ hợp lần lượt bằng 0,16 K, 0,04 K và 0,01 K. Chỉ sau phép so sánh này mới dùng nhãn để học. Ví dụ không lấy từ nhật ký.

## Dự báo ảnh hưởng tới hành động ở đâu?

- Trước giờ mở cửa, _cool_schedule thử tối đa bốn lịch trên hai kịch bản tải. Với mỗi vùng, từ bước ngay trước giờ mở cửa, độ lệch phải nằm trong giới hạn của lịch chạy ngay cộng dung sai. Chỉ hoãn nếu chênh lệch chi phí bất lợi nhất so với chạy ngay nhỏ hơn −10⁻⁶. Phân vị phía nóng đi vào biên dự phòng. Phần sưởi buổi sáng vẫn theo R26C.
- Cuối ca, _should_coast_close so chi phí chạy thêm một bước với giá trị phần nhiệt hữu ích còn giữ tới sáng. Thành phần học phụ thuộc hệ số chênh nhiệt ngoài trời, có giảm trọng số theo mức tin cậy. Đây là xấp xỉ theo mô hình. Quyết định tắt xét riêng từng AHU.
- PHYS giữ cùng hình học và cách lập kế hoạch, dùng nhiễu của mô hình nền, tắt học phần dư, phân vị và hiệu chỉnh thất thoát mới. Muốn tách tác dụng từng thành phần phải chạy thêm phép loại bỏ từng phần. Không thể dùng riêng sai số nhiệt độ một bước để kết luận về nhiều bước kế tiếp.

## Kết quả năm ca DEV-SMALL ngày 14/12/2026

[Giao thức](R41_PROTOCOL.md) và [kết quả gốc đã tổng hợp](R41_RESULTS.json). Mỗi chính sách chạy 5 × 8.640 bước, có 15.264 bước ghi nhận người trong nhà. Cả 20 lượt đều không có bước dự phòng. Kiểm tra mã băm, chuỗi thời gian, thời tiết, số người, thành phần phần thưởng và bộ đếm AHU. Các commit trong đợt đo khác nhau ở công cụ phân tích và tài liệu. Mã điều khiển, bộ chạy từng ca và đầu vào được đối chiếu bằng SHA-256.

### Học có cải thiện dự báo?

Mỗi vùng được chấm 8.542 lần sau khi bỏ 96 chuyển tiếp đầu. Gộp theo 2.502.806 mẫu vùng–bước trên quỹ đạo R41. MAE là trung bình trị tuyệt đối của sai số. RMSE lấy căn sau khi gộp bình phương sai số. Các mẫu cùng một tòa nhà có tương quan.

| Dự báo số đo kế tiếp | MAE (K) | RMSE (K) |
|---|---:|---:|
| Giữ nguyên số đo | 0,023762 | 0,096325 |
| Cân bằng nhiệt thích ứng kế thừa | 0,007201 | 0,026855 |
| Vật lý cộng phần dư RLS | 0,005964 | 0,026211 |
| Tổ hợp Hedge của R41 | 0,005722 | 0,026120 |

So với dự báo vật lý, tổ hợp giảm MAE 20,54% và RMSE 2,74%. So với RLS riêng, MAE giảm thêm 4,06%. Trên 90.167 mẫu có biến thiên dự kiến trên 0,08 K, MAE giảm từ 0,06985 K xuống 0,05962 K. Độ phủ thực nghiệm phía trên 98,57%, phía dưới 98,51%, cả hai phía 97,08%. Độ phủ cao hơn mức danh định có thể đi kèm biên rộng. Chưa đo mức tối ưu của độ rộng.

### Học có cải thiện điều khiển?

Mỗi ca có trọng số bằng nhau. Mất mát càng thấp càng tốt. Hai cột cuối là R41 trừ PHYS, nhân một triệu.

| Khí hậu | M46 | M50 | PHYS | R41 | ΔL × 10⁶ | ΔC × 10⁶ |
|---|---:|---:|---:|---:|---:|---:|
| Fairbanks | 0,042112818 | 0,041962491 | 0,041962491 | 0,041962491 | 0 | 0 |
| Denver | 0,003581802 | 0,003570851 | 0,003574099 | 0,003574099 | 0 | 0 |
| Phoenix | 0,001179125 | 0,001181285 | 0,001183318 | 0,001183312 | −0,0053 | +0,0063 |
| Atlanta | 0,004006914 | 0,004000802 | 0,004010981 | 0,004000319 | −10,6616 | −12,4487 |
| Singapore | 0,005348324 | 0,005340158 | 0,005404862 | 0,005340158 | −64,7038 | −66,9731 |
| Trung bình | 0,011245796 | 0,011211117 | 0,011227150 | 0,011212076 | | |

R41 giảm mất mát trung bình **0,1343% so với PHYS** và đạt giới hạn từng ca (ΔL ≤ 10⁻⁷, ΔC ≤ 10⁻⁶) ở cả năm ca. Hành động trùng mã băm ở Fairbanks và Denver. Tại Atlanta và Singapore, phạt tiện nghi giảm nhiều hơn mức tăng phạt chi phí và carbon. Vì thế không diễn giải kết quả này thành tiết kiệm điện.

**Bảo lưu M46.** R41 giảm trung bình 0,29985% so với M46 nhưng Phoenix vượt cả hai ngưỡng với ΔL = +4,1878 × 10⁻⁶ và ΔC = +1,3382 × 10⁻⁶. R41 cao hơn M50 0,00855% về mất mát trung bình, vượt ngưỡng mất mát tại Denver và Phoenix. Tại Singapore, R41 và M50 cho chuỗi hành động trùng nhau. Phần học mới chủ yếu khắc phục rủi ro hoãn quá lâu do cơ chế lập lịch mới tạo ra. Không dùng kết quả này để tuyên bố vượt M50 hay suy điểm [Kaggle](R41_KAGGLE.md).

### Nếu thầy hỏi “chỉ cho tôi một quyết định do ML thay đổi”

**Phoenix.** [Thử nghiệm cùng trạng thái](R41_PHOENIX.json) chạy lại đầy đủ quỹ đạo R41 và xác nhận trùng mã băm hành động. Với mỗi lần xét tắt AHU, tính thêm các quyết định giả định mà không gửi chúng vào mô phỏng. Ba công tắc là hiệu chỉnh phần dư, phân vị phía nóng và hiệu chỉnh thất thoát. Có 1/120 lần xét thay đổi theo tổ hợp. Tại bước 4.475 tính từ 0, AHU chỉ số 2, cả bốn tổ hợp bật phần dư đều chọn tắt. Cả bốn tổ hợp bỏ phần dư đều chọn chạy. Log sau bước lúc 19:00 ngày 04/12/2023 ghi 5 AHU chạy với R41 và 6 với PHYS. Đây là tác động lên một quyết định. Hai quỹ đạo chạy riêng còn khác số AHU bật ngày 18/12. Không gán tổng chênh lệch cả tháng cho duy nhất bước 4.475.

**Atlanta và Singapore.** [Sáu lượt mô phỏng bổ sung](R41_COOLING.json) được chọn sau khi thấy hai ca này có chênh lệch lớn. Mỗi lượt chạy lại từ đầu trong 8.640 bước, không có bước dự phòng. Chỉ thay việc sử dụng đầu ra học trong _cool_schedule, giữ nguyên học trực tuyến và quyết định cuối ca. Khi bỏ phân vị, bộ lập lịch dùng mức nhiễu kế thừa. Số hoãn tính theo AHU–bước, nhiều AHU có thể cùng hoãn trong một bước.

| Hiệu chỉnh nhiệt độ | Phân vị trên | Hoãn Atlanta | L Atlanta | Hoãn Singapore | L Singapore |
|---|---|---:|---:|---:|---:|
| Tắt | Tắt | 508 | 0,004010981 | 340 | 0,005404862 |
| Tắt | Bật | 477 | 0,004010121 | 339 | 0,005404646 |
| Bật | Tắt | 40 | 0,004000467 | 0 | 0,005340158 |
| Bật | Bật (R41) | 38 | 0,004000319 | 0 | 0,005340158 |

So hai hàng cùng bật phân vị, thêm dự báo phần dư giúp giảm mất mát 0,2444% ở Atlanta và 1,1932% ở Singapore. Khi đã có dự báo phần dư, bật thêm phân vị giảm 0,00368% ở Atlanta và không đổi hành động ở Singapore. Hai tác động có tương tác, không cộng các phần trăm. Đó là bằng chứng tại hai ca đã xem, chưa kiểm tra trên dữ liệu giữ kín.

## Tự kiểm tra

Chạy từ gốc nhánh nghiên cứu trong môi trường dự án, cây Git sạch và thư mục kết quả mới. Python 3.12. Các công cụ bảo vệ kết quả cũ bằng cách từ chối ghi đè. Bộ đo này tách khỏi loạt 25 lượt trong báo cáo.

~~~bash
python -m pytest -q tests
python -m team_tools.package_thermal41
python -B team_tools/batch_thermal41.py dev 8640 4 M46-0 M46-1 M46-2 M46-3 M46-4 M50-0 M50-1 M50-2 M50-3 M50-4 PHYS-0 PHYS-1 PHYS-2 PHYS-3 PHYS-4 R41-0 R41-1 R41-2 R41-3 R41-4
python -m team_tools.audit_thermal41
python -m team_tools.probe_thermal41
for a in no_residual no_quantile neither; do
  python -m team_tools.cooling_thermal41 "$a"
done
mkdir artifacts/thermal41/singapore
ln -s ../runs artifacts/thermal41/singapore/runs
for a in no_residual no_quantile neither; do
  python -c 'import sys; from team_tools import cooling_thermal41 as m; m.INDEX=4; m.FOLDER=m.FOLDER/"singapore"; m.run(sys.argv[1])' "$a"
done
~~~

Đối chiếu các trường actions, values và bộ đếm. Thời gian chạy, mã commit và mã băm của biên bản chứa thời gian có thể thay đổi. Codex hỗ trợ sửa bản nháp local, lập trình, kiểm thử, chạy phép so sánh, đóng gói, gửi chấm và biên soạn phần ôn tập. Tham khảo [nguồn kế thừa](../SOURCES.md). Nhóm cần tự xác nhận phần việc cá nhân.
