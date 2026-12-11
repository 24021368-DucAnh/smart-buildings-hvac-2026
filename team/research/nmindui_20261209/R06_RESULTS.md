# R06 đã audit: không đổi phương án, giữ R04

**VERIFIED · KEEP_R04.** Lượt `r06-e9ffdd3c8111` có đủ 5 ca × 2 policy × 8.640 bước, 10 arm đã xác minh và không có lỗi audit. User chạy Kaggle; Codex kiểm và xuất báo cáo từ ZIP đã nhận, không chạy benchmark mới.

Mean loss R04 và R06 cùng bằng **0.011317605413919627**. Delta bằng 0, mức giảm tương đối bằng 0%. Không promote R06; giữ R04 làm baseline.

| Ca | Loss R04 = R06 | Delta loss | Đề xuất không ràng buộc đổi row | R06 chấp nhận |
| --- | ---: | ---: | ---: | ---: |
| Fairbanks | 0.042348683991637395 | 0 | 834 | 0 |
| Denver | 0.003657007544324255 | 0 | 446 | 0 |
| Phoenix | 0.0011926619459696095 | 0 | 414 | 0 |
| Atlanta | 0.004022550132179379 | 0 | 255 | 0 |
| Singapore | 0.005367123455487499 | 0 | 4 | 0 |

Weighted comfort, cost, carbon và các meter tổng hợp electricity cost, gas cost, total cost, carbon đều có delta 0 ở mỗi ca. Đây là equality của metrics đã audit; chưa phải đối chiếu toàn bộ action trace để chứng minh bit-exact.

## Bộ lọc có hoạt động nhưng không tạo thay đổi mới

Có **101.855 lần xếp hạng**, **1.953 đề xuất đổi winner** theo score không ràng buộc, nhưng tất cả bị loại: `accepted = rank_changed = 0`. Có 27 lần giữ OFF; `off_to_on = 0`.

Counter ghi 438.255 row phụ qua điều kiện yếu. Đây là tổng row được đếm lặp qua các quyết định, không phải số trạng thái hoặc action độc lập. Counter không phân biệt row tương đương vật lý với mức giảm proxy dưới ngưỡng tie. Không có row mới được R06 chọn với mức giảm strict score đủ ngưỡng.

1.953 đề xuất được tính tại các trạng thái R06 đi qua, khác tổng 1.948 lần đổi winner của trial R05 trước. Không gộp các counter thuộc hai trajectories khác nhau.

Hai gate không đạt là gain và rank-change activation; năm gate còn lại đạt. `component_guard = true` trong khi accepted bằng 0 chưa cung cấp bằng chứng về lợi ích của guard trên các action mới trong episode. Pressure trim kế thừa từ R04 vẫn kích hoạt; đó không phải activation của phần chọn row mới ở R06.

## Diễn giải và quyết định tiếp theo

Trong protocol này, R06 là **no-op về lựa chọn row bổ sung**. Các counter chưa cho biết từng đề xuất bị chặn bởi component nào, nên chưa thể quy nguyên nhân cho một constraint duy nhất hoặc tự nới tolerance.

Ưu tiên tiếp theo là phân tích đánh đổi và các đề xuất bị loại trước khi thêm constraint. Ứng viên pump witness trong `R06_PLANT_WITNESS_CANDIDATE.md` vẫn chưa chạy source verifier. Nó không giải thích một pump regression đã quan sát trong trial này, vì trial không có lần đổi winner nào được R06 chấp nhận. Chưa viết hoặc promote R07.

## Nguồn và phạm vi audit

- Source: `c5cdc333293d818c97002638b5f985ee52b4ca1f`.
- Snapshot Kaggle: `4ccc84418870e41a5487ef7db84c0288e961083e`.
- ZIP kết quả SHA-256: `29812b71f2e24fd4dbca409cbe56b6d9c3fc0a085dc5f4ff64e620451dfc6530`.
- ZIP source SHA-256: `30bcc20b3f3be9ee2b60df19d5b7fb64927eaa342731f4f5c2a09d4105d11e00`.

User dán summary trong attachment. Bytes dán khác member trong ZIP, nhưng parsed JSON khớp hoàn toàn. Audit 01 bị từ chối ở kiểm tra byte equality và được giữ nguyên ở local. Audit 02 dùng nguyên byte của member cố định `r06-summary.json` chép từ ZIP và đạt VERIFIED. Đây là equality nội bộ cùng archive, không phải một lượt tải summary độc lập hoặc một lần chạy lặp lại. Không sửa hoặc nới auditor.

Source/input pins, 10 receipts, diagnostics, reward components và bảy gate vẫn được tái kiểm từ raw export cùng package local đã khóa.

Driver mất 10.038,29 giây; notebook kể cả setup mất 10.112,24 giây, khoảng 2 giờ 48 phút 32 giây. Không suy person-hours từ các số này. Hai PNG đã được mở kiểm nhãn R06−R04, đủ năm ca và các delta bằng 0.

[Audit portable](r06_verified_20261211/audit.json) · [Báo cáo đầy đủ](r06_verified_20261211/R06_RESULTS.md) · [JSON](r06_verified_20261211/R06_RESULTS.json) · [Counters CSV](r06_verified_20261211/guard_diagnostics.csv) · [Received provenance](r06_verified_20261211/received_provenance.json).

DEV-SMALL đã được dùng để thiết kế, không phải unseen holdout, điểm leaderboard hoặc human release approval. Không suy điểm Kaggle R06 từ các submission R04/R05 trước. Nguồn kế thừa và AI assistance được giữ trong payload; giờ công cá nhân chưa có log thì để unknown.
