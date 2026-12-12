# R27/M47 — Đồng bộ điều khiển với giờ kết thúc dịch vụ

Ngày 12/12/2026. Giữ R04 làm chuẩn dự án. So sánh trực tiếp R20 → R27
để tách một thay đổi khỏi cơ chế earned margin. R20 hiện dùng cùng mã margin
với nhánh r20-earned-margin nhưng pressure_trim có tách hàm ở nhánh này.
Không lấy trực tiếp điểm hay receipt từ nhánh khác làm đối chứng.

## Cơ sở

Trong log R04, tổng loss tại mốc 19h lần lượt xấp xỉ 0,993 / 0,068 / 0,026 /
0,164 / 0,198 ở Fairbanks, Denver, Phoenix, Atlanta, Singapore. Không có người
ở mốc này trong năm log. Dữ liệu từ r26-fairbanks-20261212-01 và
r23fast-{denver,phoenix,atlanta,singapore}-20261212-01, mỗi lượt arm 001.
Đây là lượng loss quan sát được, không phải mức có thể tiết kiệm chắc chắn.
Environment.step gửi lệnh rồi mới wait_time và ghi reward. Có thể còn tác động
tới người ở phút cuối hoặc năng lượng phải bù hôm sau.

## Thay đổi

- A dùng đường điều khiển OFF có sẵn để ghi đúng dòng khí và nhiệt thực cấp.
- B kiểm tra giờ từ sin/cos, hai bước đang phục vụ cách nhau 5 phút, giờ kết
  thúc từ metadata và cờ comfort_mode_soon bằng 0. Cờ này nhìn trước một giờ,
  chỉ để kiểm tra chéo. Chỉ đổi engaged tại đúng một bước trước giờ kết thúc.
- C giữ quy tắc van và bơm của R20, không ép trực tiếp tensor đầu ra.
  Không dùng ID, ngày cụ thể, số người tương lai hay log khi suy luận.

## Sàng lọc đã chọn trước

Một cặp Fairbanks 8640 bước R20/R27, 1 worker 1 luồng, tối đa 1800 giây
mỗi lượt và 3600 giây tổng, không retry. Yêu cầu receipt hợp lệ, không guarded,
có closing_steps, số lần bật AHU tại mốc đóng cửa giảm, loss giảm ≥0,1%
và Δcomfort ≤1e-6 so với R20. Tách riêng 19h, trước 19h và sáng hôm sau.
Nếu đạt, cần khẳng định trên các ca còn lại và đối chiếu R04 trước khi promote.
Không suy ra điểm Kaggle. Giữ ngưỡng comfort gốc của R04 dù R20 từng vượt.
Mã và phân tích có Codex hỗ trợ, chưa xác định giờ công. Nguồn R20 từ nhóm,
thích nghi CtrlX https://github.com/MorS1337/sb26-stop-heating và nmindui
V2 (xem PROVENANCE.json, Apache-2.0). Không thay simulator.
