# R07: cơ sở, phương pháp và phạm vi đóng góp

R07 là candidate mới trên R04, chưa chạy unit/smoke/full/Kaggle. Động lực trực tiếp đến từ shadow Fairbanks2016 đã kiểm receipt: mọi156winner mới tăng fan/tổngcoil để mua giảm miss, còn61 làm pump tăng. Vì thế giữ bộ chọn R04 và thử can thiệp riêng vào water target, thay vì tiếp tục nới dominance guard.

## SciSpace giúp gì?

[Supply temperature control concepts in heat pump heating systems](https://scispace.com/papers/supply-temperature-control-concepts-in-heat-pump-heating-1vfsalc2z8) xem các cách điều chỉnh supply temperature theo demand. Extraction nêu hạn chế về discomfort và ảnh hưởng người dùng/building. Heat-pump efficiency không chuyển trực tiếp thành gas-boiler savings của bài này.

[Data-Driven Predictive Control for a Hydronic Building Heating System](https://scispace.com/papers/data-driven-predictive-control-for-a-hydronic-building-ofse4i4wilnq) mô tả supply-temperature optimization với comfort/operational constraints và chuyển tiếp mượt. Nguồn tool cung cấp không xác nhận pump-electricity hoặc recovery guarantee cho R07.

[Efficient Water Supply in HVAC Systems](https://scispace.com/papers/efficient-water-supply-in-hvac-systems-3dmirribfo) đặt thermal/electrical components cùng comfort constraints trong model-based optimization. Nó nghiên cứu flow/control, không xác nhận phép đảo water-temperature ở đây.

Các mô tả trên dựa trên search excerpts và SciSpace extract_data, chưa phải independent full-PDF review. Một search hit tự mô tả là mirrored technical note/blog bị loại khỏi cơ sở học thuật. Không dùng paper để nhận novelty quốc tế, phần trăm tiết kiệm hoặc chọn pressure9. [Receipt literature](../research/nmindui_20261209/R07_LITERATURE_20261211.json).

## Thuật toán thật sự dùng

R04 trả nguyên các plan AHU; R07 copy requested coil và actual modeled supply của mọi group. Sau action R04, từ controller state đọc đúng water target vừa chọn. Với tải hiện tại, tính:

```text
Treq = max_i [Tsupply_i + Qcoil_i/(COIL_WK*sqrt(9/1.03))]
T07  = min(T04, clip(Treq,332,350))
```

Không hạ nếu thiếu group/metadata, không heating, target không active, không khả thi hoặc không thể encode hợp lệ. Chỉ kênh water setpoint đổi; current AHU/VAV/pump commands và real delivered-heat history giữ nguyên ở cùng state. Future state/action khác nhau là điều bình thường và phải đo full episode.

Float32 có thể làm target thấp hơn yêu cầu toán học; implementation chọn native ceiling, giải mã theo public normalizer rồi cast native float32 như protobuf request để kiểm predicted pressure≤9+tolerance. Normalized code đổi nhưng effective native bằng nhau không tính activation. Tolerance1e-4 K cho precision native target không nới gate loss/comfort. Infeasible case giữ R04. Error counter không được coi là pass, activation là `r07_lowered_steps`, không phải inherited pressure trim. Requested coil ở đây là output đã bị dispatcher giới hạn, trước delivered clipping; không phải toàn bộ thermal need chưa giới hạn.

## Đóng góp A/B/C có thể chứng minh

- A: kiểm liên kết target coil/air, các kênh AHU/VAV cùng state và flag-off identity, không sửa grid/observer của baseline.
- B: trace dẫn đến giả thuyết, requested-demand aggregation, gate/receipt/source-bound audit và phân biệt proxy với official reward.
- C: reset plant target có kiểm normalization/feasibility, standalone notebook và manual release/rollback R04.

Đây là engineering và experimental contribution có Codex hỗ trợ. Không tự quy mọi dòng code thành cá nhân tự viết; thuật toán water reset tổng quát đã có prior art. Khác biệt local cần được mô tả bằng ràng buộc code, test/evidence và ablation R04/R07, không bằng đổi tên.

## Điều có thể làm R07 thất bại

Hạ water có thể tăng pump electricity, làm chậm recovery hoặc giảm comfort khi future load thay đổi; tank dynamics/boost hold36steps không được đảm bảo bởi công thức cùng state. Dữ liệu43mẫu/40timestep highwater/lowpressure chỉ là lead, không chứng minh waste. Chỉ full paired run với nguyên roster/gates mới xét gain; nếu chưa đủ thì notebook chốt hôm nay vẫn R04.
