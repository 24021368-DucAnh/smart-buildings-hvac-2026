# Phân công và phạm vi đóng góp

Nhóm 3 gồm **Cù Mạnh Dũng**, **Đỗ Trung Hiếu** và **Ngọ Bùi Đức Anh**.

## 1. Phân công theo luồng công việc

Tài khoản commit phản ánh lịch sử đẩy mã theo luồng công việc, không dùng để suy đoán số giờ làm việc hay tỷ lệ dòng mã cá nhân tự viết.

| Vai | Phạm vi kỹ thuật | Dấu vết lịch sử Git |
|---|---|---|
| A · `Benn326` | Khảo sát điều khiển van gió/van sưởi từng vùng, PI chống bão hòa, đối chiếu lưu lượng VAV khi thay đổi áp suất | `62b0dde`, `56d2329`, `e2c9ae5` |
| B · `24021368-DucAnh` | Khung dữ liệu và đánh giá đối chứng, Ridge ngoại tuyến tách tòa nhà, theo dõi hành động AHU/bơm và kiểm toán đối chứng | `429e234`, `827b099`, `006641e` |
| C · `manhdung1126` | Vận hành cấp nhiệt, lập lịch phục hồi buổi sáng (Scenario MPC), phối hợp chu kỳ mở–đóng ca và các mô-đun học trực tuyến | `3597b26`, `ff978e8`, `team/hvac/` |

**Phần phối hợp chung:** nhóm cùng phát triển hạ áp bảo toàn lưu lượng (R04), hoàn thiện phương án nộp R38 ([heat_forecast.py](team/hvac/heat_forecast.py)) đối chiếu với M46 và HOLD, đồng thời triển khai và đánh giá khách quan nhánh nghiên cứu 3 tầng R41/R42 ([thermal_mpc.py](team/hvac/thermal_mpc.py), [trust_decision.py](team/hvac/trust_decision.py)).

## 2. Mã nguồn mở kế thừa

Simulator (`smart_buildings/`), bộ điều khiển gốc `nmindui V2` (`nmindui_original.py`) và ý tưởng `earned_margin` của `CtrlX` đều thuộc giấy phép Apache-2.0 và được ghi nhận đầy đủ tại [SOURCES.md](SOURCES.md), [LICENSE](LICENSE), [NOTICE](NOTICE).

## 3. Phạm vi hỗ trợ của công cụ AI

Nhóm sử dụng trợ lý lập trình AI (Codex và Antigravity) trong quá trình đọc mã nền, đề xuất giả thuyết, thiết kế đối chứng, viết/refactor mã điều khiển và kiểm thử, chạy mô phỏng cục bộ, đóng gói notebook và biên tập tài liệu (gồm cả R38, R41 và R42). Thành viên nhóm trực tiếp lựa chọn hướng đi, kiểm tra kết quả, nộp chấm trên Kaggle và chịu trách nhiệm cuối cùng về toàn bộ mã nguồn, báo cáo và phần vấn đáp.
