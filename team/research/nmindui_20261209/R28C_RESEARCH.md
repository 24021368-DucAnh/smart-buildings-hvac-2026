# R28C · Chu kỳ mở và đóng cửa

[Recovery MPC](R26_RESEARCH.md) giảm loss so với R20 tại Fairbanks và Denver.
Nhánh [Closing Step của nhóm](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/8c26745/team/research/nmindui_20261209/closing_step.py)
đổi bước cuối của ca làm việc. Khi kết hợp, nhiệt lưu trong tòa nhà cuối ngày
và trạng thái học trực tuyến có thể làm thay đổi giờ bật sáng hôm sau.

Giữ nguyên mã Closing Step từ 8c26745 và Recovery MPC từ c40715d. R28C dùng
chung một bộ ước lượng nhiệt và một lần gửi lệnh mỗi bước. Khi còn đúng năm
phút trước lúc đóng cửa theo metadata, hai quan sát hợp lệ cách nhau năm phút
và cờ lịch sau một giờ đã tắt, bộ điều khiển yêu cầu ngừng cấp gió. Van và bơm
vẫn theo bộ điều phối gốc. Cờ lịch không cho biết lúc nào người cuối rời đi.
Tắt sớm vẫn có thể ảnh hưởng đến người trong phòng. Các ngưỡng, công thức,
nguồn nmindui V2 và CtrlX theo R26C. Codex hỗ trợ tích hợp và kiểm thử.

## Đối chứng đăng ký trước

Đo mức đóng góp thêm so với R26C bằng cùng evaluator và nguồn đóng băng.
Không cộng kết quả của hai nhánh. Fairbanks trước, Denver nếu đạt. Mỗi cặp
8.640 bước mỗi bên, một worker, 1.200 giây tổng, không retry. Yêu cầu khớp
nguồn và đầu vào, không lỗi dự phòng, có đóng cửa và thay đổi thực, tổng loss
Fairbanks giảm ít nhất 0,1%, Denver không tăng quá 1e-7, tăng phạt comfort
mỗi ca tối đa 1e-6. Tách dòng 19h, khung 03–09h và phần còn lại để đo
tác động ngoài giờ đóng cửa. Không mở holdout. Hai cặp chưa đủ thay mặc định.

    python -m team_tools.run_nmindui_r24 --cycle --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r28c-fairbanks-20261212-01 --max-wall-seconds 1200

Trước khi đo, thêm ghi nội bộ vào evaluator riêng cho R28C. events.npz chứa số
người đã quan sát, sai số nhiệt quy đổi ra W, các bộ đếm rời phòng, cờ nới
nhiệt, nhóm AHU và diện tích. Dùng để kiểm tra giả thuyết định vị, không có
nhãn người theo phòng và không dùng trong notebook. Kiểm tra đồng nhất với
policy gốc khi bật ghi. Giữ file này ngoài Git.

## Kết quả · Loại R28C, giữ R26C để so sánh

[Đối chứng tại 35f40ed](R28C_RESULTS.json) gồm hai ca. Mỗi lượt đủ 8.640
bước, trong đó 2.964 bước có người. Hai policy cùng giờ, thời tiết, số người
và không có bước dự phòng do lỗi. Đã kiểm lại nguồn, dữ liệu đầu vào, CPU,
số dòng và các tổng có trọng số của CSV. Thời gian thực mỗi cặp là 600,84 s
và 1.193,51 s. Chưa có trung bình 5 ca. Giữ R04 làm chuẩn dự án.

| Ca | Loss R26C | Loss R28C | Δloss tương đối | Δcomfort mỗi bước | Δchi phí | Δcarbon |
|---|---:|---:|---:|---:|---:|---:|
| Fairbanks | 0,04211282 | 0,04196196 | −0,3582% | −8,1812e−5 | −0,2221% | −0,1445% |
| Denver | 0,00358180 | 0,00363276 | +1,4228% | +6,3420e−5 | −0,3270% | −0,3593% |

Ở cả hai ca, bộ điều khiển đổi 19 quyết định cuối ngày. Tại mốc 19h,
số lệnh bật AHU tại Fairbanks giảm từ 76 về 0, tại Denver từ 167 về 0.
Các khung giờ dưới đây lấy theo thời điểm ghi reward. Số âm có lợi.

| Ca | Δloss cộng dồn lúc 19h | 03h đến trước 09h | Giờ còn lại | Cả ca |
|---|---:|---:|---:|---:|
| Fairbanks | −1,01589 | −0,90513 | +0,61760 | −1,30343 |
| Denver | −0,06664 | −0,02756 | +0,53451 | +0,44031 |

Tại Fairbanks, phạt tiện nghi giảm 11,44%, chủ yếu vào buổi sáng. Denver
có 18 ngày tốt hơn nhưng riêng ngày 01/12 của mô phỏng đã tăng 0,51819
tổng loss. Mức phạt tiện nghi tăng nhiều nhất lúc 18h30, khi có 18 người
trong tòa nhà. Hiện tượng xảy ra trước mốc 19h nên không thể quy trực
tiếp cho lệnh tắt cuối ngày đó. Trạng thái nhiệt, dự báo và phân bổ phòng
trống đều có thể thay đổi qua nhiều ngày. Không có nhãn người theo phòng
để kết luận nhận sai. Giữ đủ mọi ngày khi đánh giá.

Denver vượt cả giới hạn loss và comfort. Không gửi M48C lên Kaggle và
không dùng kết quả này để đánh giá riêng Closing Step trên R20. Dừng theo
yêu cầu của thành viên C. Mã điều khiển không đổi sau khi thêm ghi nội bộ.
