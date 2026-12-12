# R26 · Chọn giờ sưởi từng phòng và tính cả giai đoạn phục hồi

Tại Fairbanks, [R24](R24_RESEARCH.md) giảm tổng loss trước 06h được 8,43
nhưng chỉ giữ lại 1,70 khi cộng cả ngày. Một AHU cấp khí cho nhiều phòng.
Nếu phòng sát tường lạnh nhanh hơn phòng bên trong, cho cả cụm khởi động
muộn có thể khiến phòng này thiếu nhiệt khi có người đến.

## Phương pháp

Dùng R20 làm đối chứng vì bản M36 đạt 0,00949 Public. R26 giữ nguyên
cách R20 vận hành khi có người. Trong giai đoạn sưởi trước giờ mở cửa,
khi số người quan sát được bằng 0, mỗi AHU so tối đa bốn lịch. Lịch đầu
sưởi ngay, lịch thứ hai đợi đến khi phòng cần sưởi sớm nhất phải bật.
Hai lịch còn lại hoãn từng phòng bằng một nửa hoặc toàn bộ khoảng thời
gian dự phòng. Khoảng này bằng số bước tới giờ mở cửa trừ thời gian
sưởi ước lượng từ độ lệch nhiệt theo quy tắc R04 chưa nhân hệ số.

Mỗi lịch được thử với tải vừa ước lượng và tải bất lợi hơn. Mức giảm
nhiệt đầu vào trong kịch bản bất lợi bằng noise × (1/gain + coupling)
tính bằng W mỗi phòng. Đây là kiểm tra độ nhạy với sai số mô hình.
Không gán xác suất cho hai kịch bản. Mô hình hai trạng thái dự báo nhiệt
độ không khí và nhiệt tích trong vật liệu. Dùng công thức R22 cho VAV,
coil, quạt và bơm. Áp suất dự báo theo lưu lượng lớn nhất ở từng bước.
Giữ 3 bước dự phòng trước giờ mở cửa. Khi mở cửa, cộng tải nội bộ đã học
và tiếp tục tính trong 36 bước (3 giờ).

Từ mốc dự phòng, nếu một phòng lệch khỏi dải có biên an toàn nhiều hơn
lịch sưởi ngay ở bất kỳ bước nào trong hai kịch bản, loại lịch đó. Chi phí
gồm tổng công suất quy đổi theo từng bước và phần nhiệt thiếu ở cuối
kỳ so với lịch sưởi ngay. Mỗi phòng đóng góp phần dương của chênh nhiệt
không khí chia gain và phần dương của chênh nhiệt tích nhân coupling/MASS_RATE.
Chọn lịch có chênh chi phí xấu nhất nhỏ nhất, chỉ thay lệnh khi cả hai
kịch bản cùng tiết kiệm. Chỉ áp dụng bước đầu rồi cập nhật theo quan sát.
Khi không còn lịch hoãn có lợi, AHU trở lại R20 trong đợt sưởi đó.

## Giới hạn và nguồn

Bước đầu dùng phương án của bộ điều phối R20 với nhiệt độ nước quan sát,
trước khi ghép lệnh bơm chung và giảm áp bảo toàn lưu lượng. Các bước
sau dùng thời tiết hiện tại, nước tối đa 332 K, tải bơm của các AHU khác ở bước vừa qua và giả định AHU tiếp
tục chạy sau khởi động. Dự báo dùng điều khiển sưởi rút gọn. Lệnh thật
vẫn do bộ điều phối chọn từ lưới R20. Ràng buộc nhiệt trong dự báo không
bảo đảm comfort ngoài mô phỏng. Không dùng thời tiết tương lai hoặc thông
tin phòng có người từ simulator. Thời gian 3 giờ là lựa chọn nghiên cứu
dựa trên khung 06–09h, chưa chứng minh tối ưu.

- [Parisio và cộng sự](https://people.kth.se/~kallej/papers/hvac_case13.pdf)
  gợi ý kiểm tra nhiều kịch bản tải trong MPC.
- [Drgoňa và cộng sự](https://doi.org/10.1016/j.arcontrol.2020.09.001)
  cung cấp cơ sở điều khiển dự báo cho tòa nhà.
- [R20](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/9447cf5/team/research/nmindui_20261209/R20_RESEARCH.md)
  kế thừa ý tưởng earned margin của CtrlX (Apache-2.0).
  Dùng lại [nmindui V2](PROVENANCE.json), R04, R22 và R24 tại 44c51de.
  Codex hỗ trợ lập trình, phân tích và kiểm thử. Chưa có giờ công cá nhân.

## Đối chứng đăng ký trước

Fairbanks trước, Denver nếu Fairbanks đạt. R20 và R26 cùng nguồn, mỗi bên
8.640 bước, 1 worker, 1.200 giây mỗi cặp, không thử lại. So sánh theo cặp,
không suy ra trung bình 5 ca. Đòi hỏi xác minh nguồn, đầu vào, không fallback
do lỗi, có thay đổi hành động, loss Fairbanks giảm ít nhất 0,1%, chênh phạt
comfort có trọng số ≤ 1e-6. Denver kiểm tra hồi quy, chênh loss ≤ 1e-7 và
cùng giới hạn comfort. Đo riêng 03–06h, 06–09h và phần còn lại để thấy
chi phí bù. Không mở holdout. Không nâng bản chính từ hai ca.

    python -m team_tools.run_nmindui_r24 --recovery --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r26-fairbanks-20261212-01 --max-wall-seconds 1200

### Sửa mô hình bơm trước khi chấm R26

Dừng r26-fairbanks-20261212-01 tại 0b47b23 trong lúc chạy R20 sau khi
review phát hiện thiếu ngưỡng bơm ở dự báo bước đầu. Chưa có cặp kết quả,
chưa chạy candidate. Giữ hồ sơ INTERRUPTED. Với yêu cầu 0,5 W và 1 W khi
không có AHU khác bật bơm, dự báo phải cho 0 W. Hai test thất bại trước
sửa, 54 test đạt sau sửa. Dự báo vẫn dùng nhu cầu của AHU khác từ bước
gần nhất. Chạy lại cặp với nguồn mới, đổi hậu tố từ -01 thành -02.

## R26C · Recovery MPC, bản chạy c40715d

Để tránh trùng số với [Opening Feedback 7155ccd](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/7155ccd),
dùng nhãn R26C cho Recovery MPC khi trao đổi. Tên lớp và gói M46 gốc được giữ
nguyên để khớp lượt chạy. Hai thuật toán khác nhau.

[Hai cặp đã đối chiếu](R26C_RESULTS.json) có 8.640 bước mỗi lượt, 2.964 bước
có người, khớp giờ và số người trong từng cặp. Không có bước lỗi dự phòng.
Mỗi thành phần dưới đây là mức phạt trung bình một bước theo trọng số chính thức.

| Ca | Loss R20 | Loss R26C | Thay đổi | Δcomfort | Δchi phí | Δcarbon |
|---|---:|---:|---:|---:|---:|---:|
| Fairbanks | 0,04231468 | 0,04211282 | −0,4770% | −5,446e−6 | −5,935e−5 | −1,371e−4 |
| Denver | 0,00358325 | 0,00358180 | −0,0403% | +1,072e−7 | −4,863e−7 | −1,065e−6 |

Tại Fairbanks, tổng loss giảm 7,604 trước 06h, tăng 3,456 lúc 06–09h
và tăng 2,404 trong thời gian còn lại. Sau cả ca chỉ tiết kiệm 1,744.
Trong 607 lần đổi quyết định, cả 607 lần đều hoãn cả AHU. Denver có
15 lần hoãn cả AHU và 18 lần giữ lại một số phòng. Không thể quy riêng
lợi ích cho lịch từng phòng. Phạt comfort Denver tăng 0,901% từ mức nền
rất nhỏ. Mức tăng tuyệt đối nằm trong giới hạn đã chọn.

Cả hai cặp đạt tiêu chí thử nghiệm. Chưa có trung bình 5 ca, chưa thay
bản chính. Thời gian thực lần lượt 574,97 s và 1.047,56 s. CPU mỗi lượt
xem JSON. Để lặp lại cặp Denver, dùng lệnh Fairbanks với scenario
building_train_2/denver_8 và prefix r26-denver-20261212-01 tại c40715d,
trong thư mục chưa có kết quả. Mỗi lượt mới dùng tên riêng.

### Độ nhạy theo ngày và trạng thái nộp

Tại Fairbanks, ca 8.640 bước chạy từ 06h05 ngày 01/01 đến 06h00 ngày
31/01. Riêng ngày cuối giảm 0,7751 trên 1,7441 tổng loss tiết kiệm (44,4%).
Mô phỏng dừng trước khi thấy phần sưởi bù sau 06h. Nếu chỉ tính 29 ngày
đủ 288 dòng theo lịch, tổng loss vẫn giảm 0,9690. Denver giảm 0,01248
trên toàn ca, nhưng nếu bỏ riêng ngày có lợi nhất (06/11) thì tăng 0,00286.
Đây là kiểm tra độ nhạy sau thí nghiệm, không dùng thay kết quả chính.

[Kaggle V1](https://www.kaggle.com/code/dxngcm/team3-r26c-recovery-mpc-m46?scriptVersionId=381657489)
nhập từ commit 08a3ffd, CPU, Internet tắt. Gateway thành công 863,4 s.
Lượt nộp đã xuất hiện ở Submissions, Notebook Running lúc 15h18 ngày 12/12.
Chưa có điểm Public khi ghi. Không thay final selection.
