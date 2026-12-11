# R07 full: water reset hoạt động nhưng chưa giảm tổng loss

Kết quả ngày 11/12/2026: **VERIFIED / KEEP_R04**. Raw auditor xác minh đủ 10 arms, năm ca, mỗi arm8640 bước, source snapshot `5188e8f224f65779cc85db88cc08d903c240d4ed`. Không promote R07, không sửa controller/gate.

## Kết quả từng ca

Delta là R07 trừ R04, loss thấp hơn tốt hơn. Phần trăm dùng loss R04 của từng ca.

| Ca | Loss R04 | Loss R07 | Thay đổi | Reset steps |
|---|---:|---:|---:|---:|
| Fairbanks | 0.042348683991637395 | 0.04237375996322549 | +0.0592131% | 1336 |
| Denver | 0.0036570099643347055 | 0.0036580255461714202 | +0.0277708% | 644 |
| Phoenix | 0.0011926619459696095 | 0.0011925138483156337 | −0.0124174% | 36 |
| Atlanta | 0.004022550132179379 | 0.004022550132179379 | 0% | 0 |
| Singapore | 0.005367123455487499 | 0.005367123455487499 | 0% | 0 |

Mean R04 **0.011317605897921718**, R07 **0.011322794589075884**; delta +0.000005188691154166605, tức loss tăng **0.04584619045%**. Gain gate yêu cầu giảm ít nhất0.1% nên fail. Fairbanks/Denver vượt per-case loss tolerance1e-7. Comfort, activation, source/input và water-reset contract gates đều qua. Comfort gate qua không có nghĩa comfort từng ca hoàn toàn bằng nhau.

R07 reset2016/8183 heating decisions trên43200 decisions, max18K, sum target reductions27723.858825683594K. Không capture/metadata/bounds error, không tăng target hoặc predicted nominal pressure excess. Không phải no-op giống R06. Atlanta/Singapore không reset và loss/meters bằng R04; không suy toàn action trace bit-exact từ metric equality.

## Vì sao tổng loss xấu hơn?

| Ca | Delta electricity cost | Delta gas cost | Delta total energy cost | Delta emitted carbon |
|---|---:|---:|---:|---:|
| Fairbanks | +7.8962653 | −0.5151098 | +7.3811555 | +1.0930482 |
| Denver | +2.1323003 | −0.3431464 | +1.7891539 | −1.0454894 |
| Phoenix | +0.0463766 | −0.0105639 | +0.0358127 | −0.0387835 |
| Atlanta/Singapore | 0 | 0 | 0 | 0 |

Tổng năm ca: electricity cost tăng10.0749421, gas cost giảm0.8688201, net energy cost tăng9.2061221. Đây là measured cost units của simulator, không phải kWh. Weighted cost/carbon còn phụ thuộc chuẩn hóa và trọng số official reward; không đồng nhất total raw cost với tổng loss. Phoenix chẳng hạn raw energy cost tăng nhưng giảm carbon đủ bù để loss giảm nhẹ.

Fairbanks: weighted comfort giảm7.47459e-7 nhưng weighted cost tăng2.44959e-5 và carbon tăng1.32763e-6. Denver: cost/comfort tăng, carbon giảm chưa bù đủ. Do đó không sửa vấn đề bằng nới comfort guard: gate comfort vốn đã qua.

## Cơ chế: khả thi pressure chưa phải tối ưu năng lượng

R07 chọn water target nhỏ nhất trong giới hạn để requested coils hiện tại có predicted pressure≤9. Công thức chỉ kiểm khả năng cấp tải ở mô hình cùng state. Nó không so tổng điện, gas, carbon hoặc ảnh hưởng tank/recovery trong tương lai.

Ở fixed requested load/supply, controller dùng:

```text
want_i = Q_i / (K * (Twater - Tsupply_i))
pressure ≈ 1.03 * max(want_i)^2
```

Khi water thực thấp hơn, lift giảm nên pressure cần có thể tăng. Source simulator `pump.py` tính công suất bằng flow × density × gravity × head / efficiency. Vì vậy áp lực thấp hơn ngưỡng9 vẫn có thể tốn điện hơn baseline có pressure thấp hơn nữa. Tuy nhiên R07 giữ nguyên current pump action ở cùng state; tác động setpoint đi qua nhiệt độ nước/trajectory các bước sau. Không coi target setpoint là actual tank temperature tức thời.

**Đã đo:** electricity cost toàn building tăng. **Chưa đo độc lập:** pump electrical energy theo thời gian hoặc tỷ lệ phần điện tăng do pump/fan/chiller. CSV này không có pump meter riêng, nên pump là cơ chế phù hợp source để điều tra, chưa là kết luận attribution từ raw data.

## Có người/vắng người: tránh suy sai từ smoke

| Ca | Occupied steps | Delta occupied contribution | Unoccupied steps | Delta unoccupied contribution |
|---|---:|---:|---:|---:|
| Fairbanks | 2964 | +4.9353860e-6 | 5676 | +2.0140586e-5 |
| Denver | 2964 | +4.6251190e-6 | 5676 | −3.6095371e-6 |
| Phoenix | 3117 | +3.2926350e-6 | 5523 | −3.4407326e-6 |
| Atlanta | 3121 | 0 | 5519 | 0 |
| Singapore | 3098 | 0 | 5542 | 0 |

Mỗi contribution dùng mẫu số8640, nên hai cột cộng lại thành delta full. Đây là chia thời gian theo occupancy, không phân loại reset events và không chứng minh causal effect. Không dùng bảng này để bật reset chỉ khi unoccupied: ảnh hưởng có thể kéo sang thời đoạn có người. Smoke288 toàn occupancy0 và gas giảm không đại diện cho full episode.

## Chốt và hướng tiếp theo

- R04 tiếp tục là baseline/lựa chọn có bằng chứng hiện tại. M17 R07 giữ nguyên để tái lập nghiên cứu; không khuyến nghị thay bản chốt bằng R07 để leo điểm từ kết quả này.
- Không sweep mức target/pressure9 hoặc thêm guard “pump không tăng” một cách mù. Với fixed load, hạ water làm yêu cầu pump tăng; một guard quá chặt có thể biến candidate thành no-op như R06.
- Bước phát triển tiếp cần tối ưu **official weighted objective của toàn AHU–plant**, hoặc đổi cơ chế có tiềm năng đủ lớn. Trước candidate mới, định lượng độ lớn tối đa, xác định observable dùng ở inference, xây phép đối chứng giữ R04. Không tắt theo tên city/scenario, không lựa chọn Phoenix hậu nghiệm rồi coi là generalization.
- Phần A: giải thích current-state invariants và future dynamics. B: xác nhận metrics/điều kiện reject, tách components và giới hạn attribution. C: giữ notebook R04, bind source/version và chuẩn bị candidate mới chỉ khi đủ budget/test/full evidence. Mốc đề xuất freeze23:00, deadline user trước23:59 vẫn giữ.

## Bằng chứng và giới hạn

[Portable audit/report/PNG/windows](r07_verified_20261211/README.md), [raw independent crosscheck](r07_verified_20261211/raw_crosscheck.json), [phương pháp/code B](../../report/B_R07_ACCOUNTING_METHOD.md). Driver8265.01s, tổng setup+run8322.15s, không quy thành giờ công cá nhân.

User gửi pasted summary và ZIP; JSON semantic bằng nhau nhưng bytes khác. Auditor dùng member summary nguyên byte từ ZIP, không là hai bản tải độc lập; provenance ghi rõ, checker không nới. Offline audit/report/window/crosscheck đã chạy trên export thật; không simulator/test suite mới. Unit mới reporter/windows vẫn NOT RUN. Phân tích/code/docs có Codex hỗ trợ, person-hours unknown.

Chưa có score R07 leaderboard và chưa đạt mục tiêu0.00938. DEV loss khác leaderboard loss; không suy điểm nộp từ tỷ lệ trên.
