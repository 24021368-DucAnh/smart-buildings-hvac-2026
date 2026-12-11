# B — Phân tích R07 từ bằng chứng, không từ proxy

Mốc 11/12/2026: full đang chạy theo thông báo user, chưa nhận kết quả. Hai công cụ mới là offline reporting, không simulator và không thay action. Runtime tests mới NOT RUN, user chạy trước khi dùng để quyết định.

## Chuỗi dữ liệu và trách nhiệm

```mermaid
flowchart LR
  F[CPU source ZIP + manifest đã pin] --> K[Kaggle full R04/R07]
  K --> Z[Summary + raw results ZIP]
  F --> A[Source-bound auditor hiện có]
  Z --> A
  A --> V{VERIFIED full?}
  V -->|Không| R[Giữ R04 và điều tra receipt]
  V -->|Có| P[Reporter: gate + component + meter]
  Z --> W[Windows: hash + timestamp + occupancy]
  A --> W
  P --> D[A/B/C đọc evidence và quyết định]
  W --> D
  D --> S[User kiểm gateway và nộp notebook đã pin]
```

Auditor hiện có kiểm raw/source/provenance. Reporter mới kiểm lại tính nhất quán của audit được cung cấp; nó không tự chứng thực một JSON tùy ý. Window analyzer thêm đối chiếu SHA256 của ZIP và từng summary/CSV với audit. Tên policy, đủ 8640 bước, đúng thứ tự 5 ca, 10 arms, original gate và water diagnostics đều cần khớp. Smoke/partial/wrong-source không trở thành full evidence nhờ đổi tên file.

## Vì sao tách occupied/unoccupied?

Smoke trước có occupancy bằng 0 trên toàn bộ 288 bước. Nó giúp kiểm workflow và reset activation nhưng không thể trả lời occupied comfort. Tách full run theo occupancy giúp biết delta đến từ thời đoạn nào, tránh đánh giá savings bằng một đoạn vắng người thuận lợi.

Với raw reward `r_t`, occupancy `o_t` và đủ `N=8640` bước:

```text
L_occ   = -sum(r_t với o_t > 0) / N
L_empty = -sum(r_t với o_t = 0) / N
L_full  = L_occ + L_empty
Delta_occ = L_occ_R07 - L_occ_R04
```

Mẫu số chung N giữ tính cộng được. Mean trong từng window dùng số hàng riêng và không được cộng hai mean đó để ra full mean. Window rỗng có mean null, không gọi comfort đạt. Hai arm phải cùng timestamp/occupancy; không ghép theo vị trí khi dữ liệu lệch. Timestamp phải liên tiếp 300 giây và không trùng.

Raw normalized productivity regret có hướng âm; weighted comfort loss dùng dấu đảo. Các thành phần được chia tổng reward weights đúng summary, rồi kiểm tổng thành phần khớp `-agent_reward` với tolerance serialization. Tổng toàn episode tiếp tục đối chiếu với audit. Không sửa công thức reward chính thức.

## Đọc kết quả như thế nào?

1. Xem đủ ca và gates trước mean chung. Gain nhỏ nhưng một ca regression vẫn phải qua ngưỡng đã đặt.
2. Xem weighted comfort/cost/carbon tách riêng. Raw electricity/gas cost có đơn vị khác normalized loss; không cộng chéo đại lượng.
3. Đọc reset activation thực: lowered steps/heating decisions/target reduction và error counters. Không dùng inherited fan trim chứng minh water reset chạy.
4. So occupied/unoccupied contributions; đây là mô tả trajectory, không chứng minh reset event ở t gây ra loss tại t hoặc t+1.
5. Gas giảm/điện tăng chỉ gợi ý tradeoff. CSV có electricity cost tổng building, không có pump electricity độc lập; không viết “đã chứng minh pump tăng” từ meter tổng.

Đóng góp vai B: biến research question thành phép đo kiểm được; giữ nguyên đối chứng R04, định nghĩa activation/gate, kiểm nguồn/bytes, phân biệt modeled savings với actual reward và giới hạn kết luận. New tooling có Codex hỗ trợ. Human hours và quyền tác giả từng dòng cần log thật, không suy từ vai trò hoặc commit.

## File để đọc code

- [Reporter](../../team_tools/report_r07_results.py): `configured_helpers` tái sử dụng pure validator trong phạm vi CLI tuần tự và khôi phục cấu hình; `validate_audit` tính lại gates; `export` xuất bản portable và manifest cuối cùng.
- [Window analyzer](../../team_tools/analyse_r07_windows.py): `partition_pair` tính contributions; `member` kiểm hash từng file; `analyse` nối audit với raw bytes; `export` ghi JSON/CSV/Markdown và manifest.
- [Reporter tests](../../tests/test_report_r07_results.py) và [window tests](../../tests/test_analyse_r07_windows.py) chứa synthetic fixtures, kể cả fake ZIP đủ hình dạng; không phải evidence competition. Unit chưa chạy ở mốc này.

[Lệnh chạy](C_R07_RELEASE_PLAYBOOK.md). [Lộ trình hôm nay](../ROADMAP_00938_20261211.md). Không phát hành prediction notebook mới cho thay đổi tooling/docs này.


## Cập nhật sau full 11/12

R07 đã VERIFIED đủ10arms nhưng KEEP_R04: mean loss tăng0.0458462%, Fairbanks/Denver fail loss gate. Xem [phân tích đầy đủ](../research/nmindui_20261209/R07_RESULTS.md). Offline report/windows đã chạy trên export thật và có raw crosscheck độc lập; unit mới vẫn NOT RUN. Không promote R07 hoặc thay controller/notebook đã pin. Các nhãn đang chờ trong tài liệu giữ lại bối cảnh trước kết quả.
