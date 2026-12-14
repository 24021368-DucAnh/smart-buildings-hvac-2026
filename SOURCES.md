# Nguồn và thay đổi

## Nguồn mở nền tảng và kế thừa nội bộ

| Nguồn | Phiên bản, giấy phép và cách dùng |
|---|---|
| [Starter kit](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5) | Apache-2.0. Môi trường, giao diện, kịch bản và đánh giá. Giữ nguyên [LICENSE](LICENSE), [NOTICE](NOTICE) và thư mục `smart_buildings/` của snapshot nhóm. Không nhận simulator là đóng góp của nhóm. |
| [SmartBuildingbynmindui](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497) | V2, Apache-2.0 theo [bản ghi nguồn](team/research/nmindui_20261209/PROVENANCE.json). Giữ nguyên mã gốc `nmindui_original.py`. R01 thêm xử lý `reset()`. [Giấy phép](team/research/nmindui_20261209/LICENSE) và [thông báo](team/research/nmindui_20261209/NOTICE). |
| [CtrlX](https://github.com/MorS1337/sb26-stop-heating) | Apache-2.0 theo hồ sơ M50. R20 thích nghi cơ chế earned margin, kiểm tra cả nhiệt độ đo và ước lượng, xóa tín dụng ngoài thời gian đủ điều kiện. Hồ sơ M50 không ghi SHA bên ngoài này. |
| [Đề xuất giảm áp](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/ac3e07c) | Ý tưởng nội bộ nhóm; R04 thêm ràng buộc giữ lưu lượng từng vùng và kiểm tra hành động đã mã hóa. |
| [R28C](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/3597b26) và [R28](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/5d866e4) | Hai hướng nội bộ nhóm; R30 kết hợp và thêm điều kiện sưởi liên tục khi quyết định bảo vệ mới. |

[Manifest gốc M50](evidence/M50.manifest.json) lưu đường dẫn, mã băm và thông tin tại thời điểm đóng gói. Đường dẫn template R01 trong manifest thuộc [snapshot nguồn](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/827b099), không phải phụ thuộc cần mở trong nhánh này. Tệp `team_tools/m50_assets/layout.json` tách từ M50 để bảo toàn giao tiếp inference server và thông báo bản quyền.

## Chuỗi phiên bản nghiên cứu và đối chiếu

- **R26C/M46:** [Recovery MPC](research_notebooks/Team3_R26_M46_20261212.ipynb) (`Team3RecoveryPolicy`, 7 mô-đun Python; [bản nguồn 4c6c565](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/4c6c565/team/submission/experimental/RecoveryMPC)). M50 bổ sung 4 mô-đun xử lý cuối ca.
- **R38 (bản nộp học phần):** [heat_forecast.py](team/research/nmindui_20261209/heat_forecast.py) ghép R26C và R27 qua R28C, dùng Online Recursive Ridge dự báo tỷ lệ vùng sưởi để xét đóng ca. [Tài liệu R22](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/72293d4/team/research/nmindui_20261209/R22_RESEARCH.md) giải thích các hàm năng lượng kế thừa. M50 cung cấp khung đóng gói; các ô bảo vệ vùng của R28 và R30 đã được loại khỏi R38.
- **R41:** [conformal_thermal_mpc.py](team/research/nmindui_20261209/conformal_thermal_mpc.py) ([mốc c204160](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/c204160)) kế thừa M50, kết hợp hồi quy đệ quy Huber-RLS học phần dư nhiệt, trọng số mũ theo ngữ cảnh (Contextual Hedge) và cập nhật phân vị một phía bằng mất mát pinball. Tên lớp giữ tiền tố `Conformal` từ bản đầu, nhưng phép cập nhật này là phân vị trực tuyến thực nghiệm, không bảo đảm độ phủ hữu hạn mẫu.
- **R42:** [trust_decision.py](team/research/nmindui_20261209/trust_decision.py) giữ mô hình R41, so sánh hai lệnh M50 và R41 trên cùng trạng thái bằng trọng số sai số trễ và phủ quyết theo độ lệch nhiệt xấu nhất từng vùng. Công suất quy đổi và mức phạt 30.000 W/K lấy từ mã nền.

Các phương pháp thống kê và học máy đều dựa trên tài liệu học thuật tiêu chuẩn; đóng góp của dự án là cách phối hợp chúng với lịch điều khiển HVAC và kiểm chứng đối chứng trong mô phỏng.

[Phân công và hỗ trợ AI](CONTRIBUTIONS.md) · [Cuộc thi và dữ liệu](https://www.kaggle.com/competitions/neurips-2026-smart-buildings)
