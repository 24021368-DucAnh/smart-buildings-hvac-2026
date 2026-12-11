# Trạng thái hiện tại — đọc trang này trước

Cập nhật11/12/2026, giờ Việt Nam. **Mục tiêu0.00938 chưa đạt.** R04 là baseline; R08 đang full trên Kaggle **theo thông báo user**, chưa nhận kết quả/job receipt để kiểm độc lập. Không chạy full local trùng.

## Bây giờ bạn cần làm gì?

**Đã thử hai controller độc lập:** [R09/R10 kết quả](report/R09_R10_RESULTS_20261211.md). Hai paired pilot Fairbanks2016 kém R04 lần lượt0.75482%/0.79763%, đã audit và dừng; không mở full hoặc promote. 56focused tests pass. M19/M20 lưu trong `submission/rejected`, không là bản khuyên nộp. M18/R08 vẫn chờ full; R04 fallback. Không có gain mới hoặc bằng chứng0.00938.

**Không cần chạy thêm lệnh trong lúc Kaggle full đang chạy.** Khi xong, tải `r08-summary.json` và `r08-results.zip`, gửi đường dẫn hoặc file. Mình kiểm receipt/source và kết quả từng ca trước khi xét thay R04.

| Thành phần | Trạng thái / chỗ đọc |
|---|---|
| R04 | Baseline có bằng chứng; [fallback M04](submission/Team3_R04_M04_20261210.ipynb) |
| R05 / R06 / R07 | KEEP_R04; R05 kém0.00542%, R06 mean không đổi/activation0, R07 kém0.04585% trên DEV |
| R08 controller | User báo59tests pass; actual smoke288 không lỗi nhưng raised0/13heating và alloccupancy0, chưa gain |
| R08 full | USER_REPORTED_RUNNING; không suy ETA hoặc kết quả từ trạng thái này |
| Công cụ full | Offline suites49pass; [audit/report/windows playbook](report/C_R08_RESULTS_PLAYBOOK.md) |
| Nghiên cứu độc lập mới | [Cost proxy, fuel budget và giới hạn](report/OBJECTIVE_ALIGNMENT_20261211.md);30unit tests pass, không benchmark |
| Điểm leaderboard | User báo R04/R05 hiển thị0.00952; chưa có score R08 hoặc source-bound xác nhận0.00938 |

## Nguồn và notebook đang đóng băng

- CPU nghiên cứu: `kaggle-r08-cpu.ipynb` + `r08-source.zip.bin`, source snapshot `cd6a58192063ea37c51413bad3d5133d1ca5859d`; source ZIP SHA256 `1c3ccfd635e7ed7d1cd4886910bba9f99ac54acda765b7ee49ad6dbbe969ab06`.
- Competition candidate: [M18](submission/Team3_R08_M18_20261211.ipynb), control SHA256 `bd7457a62b6112c8b1b0bb898fdc2bc8351bae013603b10db6d91ccf012c602a`. Chưa có gateway/score, không coi là bản tốt hơn R04.
- [Delivery receipt](research/nmindui_20261209/R08_DELIVERY_20261211.json), [unit/smoke evidence](research/nmindui_20261209/R08_USER_VALIDATION_20261211.json). Không rebuild gói để audit một lượt đã chạy.

## A/B/C tiếp tục thế nào?

**Nghiên cứu độc lập mới đã chạy:** [plant microbenchmark](report/INDEPENDENT_PLANT_RESEARCH_20261211.md),16 ca nhân tạo trong 0,579 giây,49 tests pass. Greedy water target chỉ tốt hơn 0.07264% năng lượng quy đổi ở tải cao liên tục, kém ở hai tải thay đổi; không là reward/score hoặc cơ sở promote. Mọi ca cấp đủ heat và cùng terminal 350 K. Controller/CPU/M18 vẫn giữ nguyên. Hướng tiếp để nghiên cứu là tính gas+pump+storage theo thời gian, không sửa ngưỡng mù.

| Vai | Đã có trong lúc chờ | Khi full về |
|---|---|---|
| A: zone/air | Invariants, target-vs-currentwater, giới hạn capacity/storage và fuel budget | Đọc comfort/occupied windows, kiểm nguyên nhân regression; không suy guarantee từ công thức |
| B: evaluation/pump | Source-bound auditor/reporter/windows; diagnostic đối chiếu proxy với reward thật | Audit đủ10arms/5ca/8640, phân rã gain/components/meters/activation |
| C: plant/release | M18/source pins, fallback R04, trang bàn giao này | Đúng source/version/gates/gateway trước người dùng nộp; ghi score thật |

Giữ original gates: gain>=0.1%, từng ca delta loss<=1e-7, comfort<=1e-6, activation/provenance/boost contract hợp lệ. Nếu không đủ evidence hoặc regression, giữ R04. Proposed freeze23:00, mốc user trước23:59 hôm nay; không mở vòng full mới sau17:30 nếu không còn đủ ngân sách.

User cho phép agent tự chạy necessarylocaltests/experiments và futureKaggle uploads; tránh duplicate lượt đang chạy. Competition submit/release cần chỉ dẫn riêng. Ghi chi tiết trong [development log](DEVELOPMENT_LOG.md); các nhãn cũ trong guide/Notion giữ lịch sử, trang này là trạng thái hiện tại. Cập nhật gọn, không gửi lại nhiều khối lệnh khi chưa có việc mới.
