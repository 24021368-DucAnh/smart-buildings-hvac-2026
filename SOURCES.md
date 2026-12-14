# Nguồn mở và thay đổi

## 1. Nguồn mở nền tảng

| Nguồn | Phiên bản, giấy phép và phạm vi sử dụng |
|---|---|
| [Smart Buildings 2026 Starter Kit](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5) | Apache-2.0. Môi trường mô phỏng, kịch bản huấn luyện và khung đánh giá. Giữ nguyên `smart_buildings/`, [LICENSE](LICENSE) và [NOTICE](NOTICE). |
| [SmartBuildingbynmindui](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497) | V2, Apache-2.0 theo [PROVENANCE.json](team/hvac/PROVENANCE.json). Giữ nguyên mã gốc tại [team/hvac/nmindui_original.py](team/hvac/nmindui_original.py) cùng [LICENSE](team/hvac/LICENSE) và [NOTICE](team/hvac/NOTICE). |
| [CtrlX (`sb26-stop-heating`)](https://github.com/MorS1337/sb26-stop-heating) | Apache-2.0. Cơ chế `earned_margin` trong [dispatch.py](team/hvac/dispatch.py) kế thừa ý tưởng nới biên tiện nghi theo lịch sử ổn định, bổ sung kiểm tra đồng thời nhiệt độ đo và ước lượng cùng xóa tín dụng ngoài khung giờ hợp lệ. |

Nhóm không nhận simulator hay các thành phần mã nền nguồn mở là đóng góp tự phát triển.

## 2. Đóng góp triển khai của nhóm trong `team/hvac/`

- **[dispatch.py](team/hvac/dispatch.py) (`AdaptiveDispatchPolicy`):** hợp nhất gọn các cơ chế đã kiểm chứng trên nền `nmindui_original.py`: hạ áp bảo toàn lưu lượng từng vùng (`trim_pressure`, R04), nới biên tiện nghi thích ứng (R20), Scenario MPC khởi động/phục hồi buổi sáng (R26C) và cổng kiểm tra nhịp 5 phút cuối ca (R27).
- **[heat_forecast.py](team/hvac/heat_forecast.py) (`HourlyHeatPolicy`, bản nộp R38):** Online Recursive Ridge dự báo tỷ lệ vùng sưởi 1 giờ tới từ nhãn trễ 12 bước, bật cổng đóng ca cuối buổi khi hai dự báo liên tiếp vượt 0,5.
- **[heated_release.py](team/hvac/heated_release.py) (`HeatedReleasePolicy`, M50):** chặn nới mục tiêu cho các vùng mới đánh dấu trống khi tín hiệu đổi mới còn mơ hồ và dàn sưởi vừa chạy liên tục 4 bước.
- **[thermal_mpc.py](team/hvac/thermal_mpc.py) (`ThermalMPCPolicy`, R41):** Huber-RLS + Contextual Hedge học phần dư nhiệt 1 bước theo vùng, phân vị một phía cập nhật bằng mất mát pinball (phân vị thực nghiệm, không cam kết độ phủ conformal hữu hạn mẫu), pre-cooling MPC và quyết định dừng từng AHU cuối ca.
- **[trust_decision.py](team/hvac/trust_decision.py) (`TrustDecisionPolicy`, R42):** so sánh trực tiếp M50 và R41 trên cùng trạng thái với trọng số sai số trễ làm trơn hàm mũ và phủ quyết xấu nhất theo vùng.

Các thuật toán thống kê và học máy đều thuộc tài liệu học thuật tiêu chuẩn; đóng góp của dự án nằm ở cách thiết kế bài toán học trực tuyến có nhãn trễ, tích hợp vào hệ thống điều khiển HVAC và kiểm chứng đối chứng công bằng. Toàn bộ lịch sử các nhánh thử nghiệm trung gian (R01–R30, M50 gốc) được giữ nguyên trên nhánh `release/course-submission` và lịch sử Git.

[Phân công & hỗ trợ AI](CONTRIBUTIONS.md) · [Cuộc thi NeurIPS 2026 Smart Buildings](https://www.kaggle.com/competitions/neurips-2026-smart-buildings)
