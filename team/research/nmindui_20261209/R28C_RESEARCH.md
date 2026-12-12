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
