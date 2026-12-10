# Xuất báo cáo DEV-SMALL cho R04/R05

**Trạng thái bàn giao** · Fixture và kết xuất biểu đồ **NOT RUN**. Báo cáo số
cần `audit.json` từ lần chạy Kaggle R05 đã được đối chiếu offline.
[Hướng dẫn audit](R05_RESULTS_AUDIT_GUIDE.md)

## Chạy từ root repository

Dùng Python 3.12 và môi trường dự án đã có Matplotlib khóa trong `uv.lock`.
Đặt `$py` là đường dẫn Python của môi trường dự án; xem [bàn giao](HANDOFF_20261210.md). Chọn thư mục output mới. Audit đầy đủ trả `VERIFIED` với một trong hai quyết
định `ELIGIBLE_FOR_REVIEW` hoặc `KEEP_R04`.

```powershell
& $py -m team_tools.report_r05_results --audit artifacts/r05-kaggle-audit-01/audit.json --output artifacts/r05-kaggle-report-01
```

Exit `0` nghĩa là đã xuất đủ tệp. Exit `1` nghĩa là dữ liệu hoặc việc kết xuất
bị từ chối. Audit `INCONCLUSIVE`, audit R04, thiếu lượt, số phi hữu hạn hoặc
gates mâu thuẫn đều bị từ chối trước khi tạo thư mục báo cáo. Lần audit đủ dữ liệu
vẫn có thể kết luận `KEEP_R04`, ví dụ khi R05 chưa có lần đổi xếp hạng.

| Tệp | Nội dung |
| --- | --- |
| `R05_RESULTS.md` | Quyết định, bảng số theo từng ca, tradeoff comfort và gas, gates, mô hình fan Wh, wall time và CPU time |
| `R05_RESULTS.json` | Số với độ chính xác của audit, policy và horizon, counter đã chọn và provenance dạng hash |
| `loss_delta.png` | Delta loss theo từng ca với trục 0 và nhãn có dấu |
| `component_delta.png` | Delta weighted comfort, cost và carbon loss với trục riêng cho từng thành phần |
| `export_manifest.json` | SHA-256 audit gốc, hash nguồn và SHA-256 của bốn tệp báo cáo |

R04 là baseline, R05 là candidate. Delta bằng R05 trừ R04 và mean đặt cùng
trọng số cho năm ca. Loss thấp hơn tốt hơn. Chi phí khí đốt do simulator ghi
được giữ theo từng ca và cộng theo bộ phát triển. Modeled fan Wh là ước tính
trước và sau trim trong từng policy, trước giới hạn AHU. Bảng mô tả năm ca
DEV-SMALL. Điểm leaderboard, kiểm định thống kê và phê duyệt phát hành cần bằng
chứng riêng.

Dùng audit từ nguồn đáng tin cậy. Reporter kiểm tra schema, manifest pins giữa
các arm, thứ tự và policy của từng lượt, số học trên trường đã audit, và tính
nhất quán của gates. Xác minh ZIP, log nguồn, reward và receipt thuộc bước audit.
Bản xuất chỉ mang các trường đã chọn gồm số, tên kịch bản/policy đã khóa,
đường dẫn repo tương đối đã biết và hash. Giữ audit gốc cùng gói nguồn ở local để
đối chiếu qua SHA-256 khi cần.

## Kiểm thử thủ công

```powershell
& $py -m unittest discover -s tests -p "test_report_r05_results.py" -v
```

Fixture tổng hợp chỉ sống trong thư mục test tạm. Sau khi chạy với audit thật,
mở cả hai PNG cạnh Markdown để kiểm tra nhãn không bị cắt, dấu delta khớp bảng,
và mức tăng comfort/gas nếu có được thể hiện. Dùng trạng thái `VERIFIED` của
report cho đúng bộ so sánh đã audit. Kết quả test và kiểm tra ảnh hiện **NOT RUN**.

Reporter, fixture và hướng dẫn được Codex hỗ trợ. R05 dùng các trường do
harness của nhóm xuất trên starter kit Apache-2.0 và policy nmindui. Giờ công
chưa có số liệu. [Nguồn, revision và giấy phép](research/nmindui_20261209/PROVENANCE.json)
