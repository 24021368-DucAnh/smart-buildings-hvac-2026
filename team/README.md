# Luồng xử lý M50

```mermaid
flowchart TD
  O[Quan sát trễ, thời gian, tổng số người] --> T[Ước lượng nhiệt từng vùng]
  T --> D[Ước lượng tín hiệu rời phòng]
  D --> G{Mơ hồ và vùng còn sưởi liên tục?}
  G -->|Có| H[Giữ bảo vệ nhiệt]
  G -->|Không| B[Áp dụng quy tắc gốc]
  H --> L[Biên nhiệt và lịch phục vụ]
  B --> L
  L --> A[Phân phối khí từng AHU]
  A --> P[Hạ áp và bù độ mở VAV]
  P --> X[Lệnh quạt, van và bơm]
  X --> S[Môi trường]
  S --> O
  S --> R[Reward và log để đánh giá ngoại tuyến]
```

Sơ đồ giải thích chức năng. Trong mã, nhánh kiểm tra bảo vệ chỉ xét các lần thả phòng mới. Quyết định cũ có thể tiếp tục đến khi cờ gốc bị xóa. M50 không truy cập log tương lai.

## Đọc từ điểm vào

Trong [notebook](../notebook/Team3_R30_M50_20261212.ipynb), ô `official-server` dùng `SubmissionPolicy` kế thừa `Team3HeatedReleasePolicy`. Các tệp sau nằm trong [thư mục controller](research/nmindui_20261209/).

| Ô | Tệp | Vai trò |
|---|---|---|
| upstream | nmindui_original.py | get_action, _decide, ước lượng trạng thái và chọn kế hoạch |
| r01-wrapper | policy.py | Xóa hành động lưu khi reset |
| r04-trim | pressure_trim.py | Giảm áp suất sau khi chọn phương án |
| r20-margin | earned_margin.py | Tích lũy mức nới biên theo tình trạng nhiệt |
| r27-close | closing_step.py | Kiểm tra thời điểm kết thúc lịch phục vụ |
| r28-confidence | release_confidence.py | So sánh tín hiệu với nhiễu gần đây |
| r22-horizon | economic_horizon.py | Các hàm mô hình dùng chung |
| r24-deadline | deadline_start.py | Khởi động theo hạn, tắt chế độ horizon cũ |
| r26c-recovery | recovery_mpc.py | So sánh các lịch phục hồi theo vùng và AHU |
| r28c-cycle | service_cycle.py | Ghép phục hồi với đóng ca |
| r30-heat | heated_release.py | Kiểm tra bốn công suất sưởi mô hình trước đó |

Hai ô còn lại là bootstrap và official-server. [Layout](../team_tools/m50_assets/layout.json) giữ hai ô này, nội dung ghi nguồn và metadata của bản đóng gói. Các ô controller trong layout để trống. [Công cụ](../team_tools/m50.py) đọc tệp Python, chuẩn hóa xuống dòng, bỏ đúng những import tương đối đã ghi trong manifest vì các lớp ở cùng notebook, sau đó kiểm hash.

## Các thử nghiệm độc lập

[Điều khiển vùng ban đầu](policy/zone_controller.py) và [hồi quy Ridge](../team_tools/forecast.py) thuộc giai đoạn khảo sát. M50 không gọi hai module này. R05 cũng là một nhánh thử nghiệm tách biệt. Không suy ra một thuật toán được kích hoạt chỉ vì tệp hoặc lớp cha xuất hiện trong kho mã.
