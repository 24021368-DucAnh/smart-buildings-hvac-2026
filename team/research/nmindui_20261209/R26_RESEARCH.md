# R26 | Phản hồi sau giờ mở cửa, 12/12/2026

R24 (44c51de) giảm loss Fairbanks 0,4642% nhưng tăng phạt tiện nghi 4,005e-6.
Gần 80% phần giảm trước 06h bị bù lại sau đó. Đây là tương quan theo giờ.
R25 (5ea964e, nhánh khác) tăng loss 1% so với R20 ở Fairbanks. Không gộp hai đối chứng.

- A kiểm tra từng phòng thuộc AHU. Trong giờ đầu chế độ tiện nghi, chỉ tính bước có người toàn nhà và số đọc hữu hạn. Một phòng dưới cận lạnh làm cả AHU ghi một bước lạnh. Không biết chính xác người ở phòng nào.
- B lưu D lần thực hoãn trước mở cửa, K bước lạnh. Sau một lần có hoãn và bị lạnh, trần lần sau là min(trần cũ, max(0,D−K)), ban đầu vô hạn. Ví dụ D=4 và K=2 còn tối đa hai lần. Sau 12 bước đủ dữ liệu có người và không lạnh, nới một lần. Reset khi đổi episode. Một veto chỉ tính khi R24 thực sự đề nghị hoãn ở cùng trạng thái.
- C giữ R04 cho lệnh bật, bơm và giờ làm việc. Trần chỉ có quyền từ chối hoãn. Trạng thái nhiệt khác vẫn có thể làm hành động sau này khác.

Giả thuyết là trần này giảm tình trạng thiếu nhiệt lặp lại. Trời đổi, nhiệt độ đo trễ hoặc lạnh vốn có từ R04 có thể khiến trần quá chặt. Đây là phản hồi thực nghiệm, không bảo đảm comfort.

## Kiểm chứng định trước

Một cặp Fairbanks dev_small R04/R26, 8640 bước mỗi bên, một worker, một luồng,
1800 s mỗi bên, tổng 3600 s, không retry. Cần receipt hợp lệ, không guarded,
có cả hoãn và veto, loss giảm ít nhất 0,1%, Δcomfort ≤ 1e−6. Báo cả cost và carbon.
Một cặp chỉ sàng lọc. Nếu đạt cần cùng nguồn R24 để tách riêng tác dụng của trần,
rồi đủ năm ca trước khi xem xét. Giữ R04. Không dùng holdout hoặc tự nộp.
Tham khảo R24_RESEARCH.md và PROVENANCE.json cho R22, nmindui V2 Apache-2.0.
Mã, kiểm thử và tài liệu có Codex hỗ trợ. Chưa có số giờ cá nhân.
