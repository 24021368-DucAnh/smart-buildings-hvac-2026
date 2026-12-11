# R06: vì sao không cải thiện và bước tiếp theo

11/12/2026. R04 giữ baseline. Tài liệu này chốt bằng chứng đã có và đề xuất bước chẩn đoán tiếp theo; chưa triển khai R07.

## Hai kết quả trả lời hai câu hỏi khác nhau

**Kaggle dev_small:** mean loss R04 = R06 = 0.011317605413919627. R06 có 101.855 lượt xếp hạng và không chấp nhận lần đổi phương án nào. Cả 1.953 winner khác theo proxy không ràng buộc bị loại. Vì phần lựa chọn mới không can thiệp, nó không tạo cải thiện trên năm ca này. Không có đối chiếu toàn bộ action trace để tuyên bố bit-exact.

**Witness do user chạy:** `FOUND_DISPATCHER_LEVEL`, Python 3.12.16, NumPy 2.0.2. Trên state nhân tạo dùng chung và đủ 360 row, native reference index 2 khớp plan R04; R06 thực sự chọn index 44. Fan sau trim, chiller, coil từng zone và miss từng zone đều không tăng theo đúng guard. Áp suất bơm theo công thức composition vẫn tăng. Đây không phải regression đã quan sát trong lượt Kaggle trên.

| Đại lượng ở witness | R04 reference | R06 selected |
| --- | ---: | ---: |
| Fan proxy sau trim | 27086.4396952 | 25361.0956744 |
| Coil ở zone có reheat | 16650 | 16159.7742691 |
| Supply temperature, K | 285 | 286.5 |
| Post-trim score proxy | 68114.2354208 | 64345.8560504 |
| Pump pressure command theo công thức | 8.9669675857 | 9.0392878768 |

Các proxy không phải kWh, tiền hoặc official loss. Grid pressure của row mới là 260 trước trim; plan AHU trả về 233.28 sau trim. Hai đại lượng này khác áp suất bơm nước trong hàng cuối.

## Vì sao coil giảm mà pump tăng?

Source `nmindui_original.py` tính:

```text
lift_i = max(T_water - T_supply_i, 1)
want_i = coil_i / (COIL_WK * lift_i)
P_pump = clip(1.03 * max_i(want_i)^2, 0, 20)
```

Trong witness, water = 330 K. Supply tăng từ 285 lên 286.5 K làm lift giảm từ 45 xuống 43.5 K. Coil giảm khoảng 2.94%, còn lift giảm khoảng 3.33%; tỷ số coil/lift vì vậy tăng. Guard R06 kiểm coil nhưng không kiểm tỷ số này, nên không suy ra pump pressure không tăng.

Verifier gọi actual dispatcher/selector, rồi dùng bản chép đúng công thức pump. Nó không chạy full `_decide`, simulator hoặc meter; không chứng minh state sinh được qua `_targets`/observer/history. Vượt ngưỡng 9 chỉ xác nhận threshold crossing trong công thức; cập nhật `boost_until` thực còn cần `water_slot`. Không suy pump energy, boost thực, return hoặc score từ witness này.

## Vì sao R06 không chấp nhận gì trên năm ca?

Code chỉ đổi khi một row vừa giảm strict tổng proxy quá ngưỡng tie, vừa không tăng fan, chiller, coil **ở mọi zone** và miss **ở mọi zone** so với reference cùng state. Đây là điều kiện dominance rất chặt: một phương án tiết kiệm tổng thể có thể bị loại nếu phải đánh đổi một component hoặc một zone. Chẳng hạn reference có component bằng 0 thì mọi mức tăng dương ở component đó đều không qua; đây là hệ quả của code, chưa phải thống kê nguyên nhân trên năm ca.

Counter cho thấy không có row mới được chọn, nhưng chưa ghi component nào chặn từng đề xuất. 438.255 weak-eligible row được đếm lặp không có nghĩa có 438.255 cải tiến strict. Không kết luận một constraint cụ thể là thủ phạm hoặc float tolerance bị lỗi khi chưa có trace.

## Đề xuất ưu tiên, chưa triển khai

**Ưu tiên chẩn đoán các đề xuất bị loại rồi mới thiết kế candidate phối hợp AHU–plant.** Không tiếp tục thêm constraint để kỳ vọng giải quyết việc không kích hoạt.

1. Chuẩn bị chế độ shadow chỉ đọc/copy arrays tại selector; trả nguyên kết quả R04. Ghi reference, unrestricted winner và một số phương án gần nhất: component nào tăng, magnitude, post-trim score, supply và pump command theo cùng composition state. Giới hạn dung lượng và ghi overlap các lý do loại. Không dùng shadow để chọn action mới.
2. User chạy một lượt chẩn đoán có ngân sách trên train/dev. Run ngắn chỉ dùng tìm cơ chế, không phải bằng chứng gain. Các export hiện tại chỉ có counter tổng hợp, không thể phục dựng đầy đủ rejected arrays bằng phân tích offline.
3. Từ trace, chọn đúng một giả thuyết: hiệu chỉnh objective để tính cả downstream pump/boost, hoặc cho phép một đánh đổi có giới hạn nếu dữ liệu cho thấy dominance đang chặn phương án hữu ích. Đơn vị và trọng số phải có cơ sở; không cộng trực tiếp pressure vào energy hoặc gọi proxy là reward thật. Witness cho thấy thêm pump guard vào R06 giải quyết lỗ hổng logic này nhưng không tự giải quyết activation bằng 0.
4. Chỉ sau đó viết candidate, unit checks và đóng gói đối chứng R04/candidate. Giữ protocol/gates; full run đủ năm ca × 8.640 bước là điều kiện xét gain. Không nới gate sau khi xem kết quả. Muốn kiểm generalization cần roster chưa dùng thiết kế và quyết định team riêng; holdout hiện vẫn đóng.

Một hướng khác là dừng controller tại R04 để hoàn thiện report. Với bằng chứng hiện tại, đây là phương án hợp lý nếu thời gian ngắn. Còn một R06 chỉ thêm guard pump sẽ hữu ích cho giới hạn lý thuyết nhưng chưa có cơ sở tăng điểm; chưa ưu tiên làm bản benchmark đó.

## A/B/C có thể làm gì tiếp?

- **A:** đọc cơ chế grid/trim/dominance, lập phân loại đánh đổi và xác định các giá trị cần ghi tại selector. Đầu ra đề xuất: schema shadow + lý do chọn mẫu; chưa sửa thermal equations hoặc action.
- **B:** giữ lineage và kiểm provenance; nối reference/candidate cùng state, thiết kế thống kê lý do loại và tiêu chí tách chẩn đoán khỏi gain. Bằng chứng mới hôm nay: kiểm receipt user chạy, grid 360 row, source hashes, selected row và phạm vi kết luận.
- **C:** đối chiếu pump/boost composition và đơn vị; đưa kết quả âm R05/R06 cùng witness vào report. Diễn đạt đóng góp: đã phát hiện và kiểm chứng một giới hạn của guard ở dispatcher, chưa chứng minh cải thiện điểm hoặc novelty quốc tế.

Code và tooling có Codex hỗ trợ; không tự quy mọi dòng hoặc giờ CPU thành đóng góp cá nhân. Không có controller mới, notebook mới hoặc benchmark mới trong mốc ghi nhận này.

## Bằng chứng

- [R06 full đã audit](../research/nmindui_20261209/R06_RESULTS.md).
- [Receipt portable và hai row đã chọn](../research/nmindui_20261209/R06_WITNESS_VERIFIED_20261211.json), có hash của full receipt/grid giữ local.
- [Giải thích state và verifier](R06_PLANT_WITNESS_CANDIDATE.md), phần NOT RUN cũ giữ như lịch sử.

Agent chỉ phân tích output đã có và kiểm tĩnh; không chạy lại verifier, unit suite hoặc benchmark. Unit suite riêng của witness vẫn NOT RUN, không suy từ CLI thành passed suite.
