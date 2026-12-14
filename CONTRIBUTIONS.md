# Phân công và phạm vi đóng góp

Nhóm 14 gồm **Cù Mạnh Dũng**, **Đỗ Trung Hiếu** và **Ngọ Bùi Đức Anh**.

## 1. Phân công theo luồng công việc

Các vai A, B và C dưới đây mô tả phạm vi phụ trách. Một số commit tự động mang tên tác giả Codex. Số commit không đo được thời gian thực hiện, quyền tác giả ý tưởng hay tỷ lệ mã tự viết.

| Vai | Phạm vi kỹ thuật | Dấu vết lịch sử Git |
|---|---|---|
| A · Đỗ Trung Hiếu | Khảo sát điều khiển van gió/van sưởi từng vùng, PI chống bão hòa, đối chiếu lưu lượng VAV khi thay đổi áp suất | `62b0dde`, `56d2329`, `e2c9ae5` |
| B · Ngọ Bùi Đức Anh | Khung dữ liệu và đánh giá đối chứng, Ridge ngoại tuyến tách tòa nhà, theo dõi hành động AHU/bơm và kiểm toán đối chứng | `429e234`, `827b099`, `006641e` |
| C · Cù Mạnh Dũng | Vận hành cấp nhiệt, lập lịch phục hồi buổi sáng (Scenario MPC), phối hợp chu kỳ mở–đóng ca và các mô-đun học trực tuyến | `3597b26`, `ff978e8`, `team/hvac/` |

**Phần phối hợp chung:** nhóm cùng phát triển hạ áp bảo toàn lưu lượng (R04), hoàn thiện phương án R38 ([heat_forecast.py](team/hvac/heat_forecast.py)) đối chiếu với M46 và HOLD, đồng thời triển khai và đánh giá nhánh mở rộng R41/R42 ([thermal_mpc.py](team/hvac/thermal_mpc.py), [trust_decision.py](team/hvac/trust_decision.py)).

### Cách kiểm tra phần phối hợp

- **Điều khiển theo vùng và thiết bị chung** · Xem [dispatch.py](team/hvac/dispatch.py) để theo dõi cách hạ áp, bù độ mở van và lập lịch phục hồi.
- **Đối chứng và kiểm tra dữ liệu** · [B03](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/72293d4/team/B03_checks.json) lưu kết quả thu dữ liệu. [B04](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/72293d4/team/B04_DIAGNOSTICS.md) phân tích sai số dự báo. [R38](evidence/R38_COMPARISON.json) lưu kết quả M46, Ridge và HOLD theo từng kịch bản.
- **Quyết định cuối ca** · [heat_forecast.py](team/hvac/heat_forecast.py) lưu tín hiệu và cập nhật mô hình. [Nhật ký Denver](evidence/R38_DENVER.json) cho thấy thời điểm hai tín hiệu dẫn tới quyết định khác nhau.

## 2. Mã nguồn mở kế thừa

Simulator (`smart_buildings/`), bộ điều khiển gốc `nmindui V2` (`nmindui_original.py`) và ý tưởng `earned_margin` của `CtrlX` đều thuộc giấy phép Apache-2.0 và được ghi nhận tại [SOURCES.md](SOURCES.md), [LICENSE](LICENSE), [NOTICE](NOTICE).

## 3. Phạm vi hỗ trợ của công cụ AI

Nhóm sử dụng trợ lý lập trình AI (Codex và Antigravity) trong quá trình đọc mã nền, đề xuất giả thuyết, thiết kế đối chứng, viết/refactor mã điều khiển và kiểm thử, chạy mô phỏng cục bộ, đóng gói notebook và biên tập tài liệu (gồm R38, R41 và R42). Thành viên nhóm trực tiếp lựa chọn phương án, kiểm tra kết quả, nộp chấm trên Kaggle và chịu trách nhiệm cuối cùng về toàn bộ mã nguồn, báo cáo và phần vấn đáp.
