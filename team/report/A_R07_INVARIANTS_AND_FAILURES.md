# A — R07: điều được giữ, điều phải đo

Ngày 11/12/2026. Full R04/R07 đang chạy theo thông báo của user; chưa nhận kết quả. Tài liệu này phân tích source, không là kết luận benchmark. Controller và gói thí nghiệm giữ nguyên.

## Từ nhu cầu zone đến plant

R04 chọn supply temperature, fan và các damper để phục vụ zone. Dispatcher trả requested coil `Q_i` và supply `S_i` cho từng AHU. `Q_i` đã bị giới hạn trong dispatcher; không phải toàn bộ nhu cầu nhiệt chưa giới hạn của zone. R07 giữ nguyên lựa chọn này, chỉ xem lại water target sau khi R04 đã tính action.

Mô hình pump trong controller phụ thuộc bình phương tỷ số tải trên độ chênh nhiệt. Với hằng số truyền nhiệt `K = COIL_WK`, pressure danh định 9 và hệ số 1.03, điều kiện cùng state là:

```text
1.03 * [Q_i / (K * (Twater - S_i))]^2 <= 9
Twater >= S_i + Q_i / (K * sqrt(9 / 1.03))
Treq = max_i [S_i + Q_i / (K * sqrt(9 / 1.03))]
T07 = min(T04, clip(Treq, 332, 350))
```

Chỉ dùng công thức khi metadata/zone coverage đầy đủ và target có thể encode hợp lệ. Nếu target hiện tại không đáp ứng điều kiện hoặc không có mức giảm khả thi, giữ R04. Lấy max toàn building bảo vệ AHU cần lift lớn nhất ở state đang xét. Đây là điều kiện của mô hình/requested load, không là chứng minh comfort hay tiết kiệm toàn episode.

## Checklist A và phạm vi đóng góp

| Kiểm tra | Cơ sở | Giới hạn |
|---|---|---|
| Không đổi AHU/VAV/pump commands cùng state | Chỉ water slot được ghi lại sau action R04 | Future state khác có thể dẫn đến action khác |
| Không đổi delivered-heat history ở bước hiện tại | Observer vẫn dùng kết quả R04 đã có | Không đảm bảo toàn trajectory bằng nhau |
| Mỗi zone/group được ghi nhận đúng một lần | Metadata và coverage checks | Không suy từ building ID cố định |
| Không tăng target, chỉ giảm effective native value | Normalizer + protobuf float32 ceiling check | Normalized code khác chưa chắc actuator thực nhận khác |
| Flag-off/reset identity | Tests nguồn và counter contract | Unit pass không thay full đối chứng |

Đóng góp vai A: kiểm liên kết air/coil/water, xác định invariants và failure modes; đọc test identity/coverage và giải thích tại sao không sửa grid để tăng điểm tùy tiện. Code có Codex hỗ trợ; không tự nhận mọi dòng là người A viết hoặc suy giờ công từ commit.

## Vì sao vẫn có thể thua R04?

Hạ water giảm độ chênh nhiệt; pump có thể cần pressure lớn hơn để giao cùng coil. Giảm nhiệt target cũng có thể giảm gas/boost, nhưng tank inertia, boost hold và nhu cầu tương lai quyết định savings thực. R07 dùng requested coil đã capped nên có thể đánh giá thiếu nhu cầu recovery trong tương lai. Tại cùng state, kiểm nominal pressure không bảo đảm comfort ở các bước sau.

Smoke Fairbanks 288 bước có reset 5/13 heating steps; gas giảm, điện tăng. Cả 288 hàng mỗi arm đều occupancy 0. Vì vậy chưa có bằng chứng occupied comfort, full gain hoặc leaderboard gain. Không ngoại suy tỷ lệ smoke.

## Khi full về, A đọc gì?

Đọc `R07_RESULTS.md` cùng `R07_WINDOWS.md` sau khi audit VERIFIED. Tách delta comfort/cost/carbon và occupied/unoccupied; contribution dùng mẫu số đủ 8640 bước. Nếu comfort tăng ở occupied window, xem đây là dấu hiệu recovery cần điều tra, chưa quy kết causal cho một reset event. Raw reward CSV không có đủ telemetry để tách pump điện khỏi toàn điện building. Không gọi electricity cost tăng là đã đo pump tăng; muốn kết luận actuator phải có trace riêng.

Nếu cần R08: viết một giả thuyết cụ thể dựa trên full evidence rồi mới thiết kế safeguard. Không bật R06/reranking trở lại, không giảm fan dưới sàn simulator và không nới gate để nhận candidate.

Nguồn: [water reset](../research/nmindui_20261209/water_reset.py), [unit definitions](../../tests/test_r07_water_reset.py), [method](R07_RESEARCH_AND_METHOD.md), [smoke receipt](../research/nmindui_20261209/R07_USER_VALIDATION_20261211.json).


## Cập nhật sau full 11/12

R07 đã VERIFIED đủ10arms nhưng KEEP_R04: mean loss tăng0.0458462%, Fairbanks/Denver fail loss gate. Xem [phân tích đầy đủ](../research/nmindui_20261209/R07_RESULTS.md). Offline report/windows đã chạy trên export thật và có raw crosscheck độc lập; unit mới vẫn NOT RUN. Không promote R07 hoặc thay controller/notebook đã pin. Các nhãn đang chờ trong tài liệu giữ lại bối cảnh trước kết quả.
