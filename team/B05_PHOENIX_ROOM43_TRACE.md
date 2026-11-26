# B05 — Truy vết phòng 43 tại Phoenix

Phân tích ngày 26/11/2026. Mốc 14/12/2023 17:15 dùng đồng hồ của mô phỏng.

## Mục tiêu và đầu vào

Truy nguyên chênh lệch nhiệt độ phòng 43 bằng hai bộ log đã lưu của `building_train_4/phoenix_8`. PID-water gốc kế thừa starter kit Apache-2.0, với nội dung bộ điều khiển khớp `6fb101e`; mã nguồn chạy đối chứng theo receipt là `3dd6b3a`. Lượt gốc `base-20261125-214314-8640-building_train_4-pid_water` và lượt thử `phoenix-precool-full-01`. Dùng `ahu_log.csv`, `timeseries.csv`, `reward_components.csv`, trace ghi đè và phân rã regret đã xác minh. A Stage1 và Kaggle nằm ngoài phép so này.

## Cách kiểm

- Ghép mỗi cặp log theo timestamp duy nhất. Kiểm đủ 8.640 mốc, mỗi mốc cách 5 phút, nhiệt độ ngoài trời khớp, và đối chiếu hash summary, source và dữ liệu cấu hình. Kiểm API ghép bằng Context7 và chạy pandas 2.3.3 tại máy gốc.
- Ánh xạ từ topology và đối chiếu với capture B03. Phòng 43 do VAV_43 của AHU 5 phụ trách; cột logger là `zone_37_temp`, cột AHU là hậu tố `_4`. Log AHU gắn với bước kết thúc tại timestamp. VAV lưu nhiệt độ từ đầu bước, nên nhiệt độ vật lý tại mốc kết thúc lấy từ dòng kế tiếp. Đầu vào PID của một bước lấy từ mẫu VAV đã có trước action.
- Kiểm công thức quyết định ON/OFF trên 16 bước ở cả hai lượt. Kiểm ban đầu giả định dùng phòng lệch nhất, kết quả lệch sáu dòng. Đọc lại source xác nhận PID-water thực tế dùng **trung bình nhiệt độ các VAV của AHU**. Dùng trung bình và đúng độ trễ khớp **32/32** trạng thái. Receipt riêng ghi SHA-256 từng CSV.

## Đoạn làm phòng 43 nóng hơn

| Khoảng bước | PID-water gốc — AHU 5 / lưu lượng / nhiệt độ log | Lượt thử — AHU 5 / lưu lượng / nhiệt độ log | Nhiệt phòng cuối bước, gốc / thử |
| --- | --- | --- | --- |
| 17:05–17:10 | ON / 3,152 m³/s / 292,03 K | OFF / 0 m³/s / 296,09 K | 297,81 / 298,18 K |
| 17:10–17:15 | ON / 5,528 m³/s / 290,62 K | OFF / 0 m³/s / 295,84 K | 296,48 / 298,65 K |
| 17:15–17:20 | ON / 1,261 m³/s / 293,84 K | ON / 3,182 m³/s / 292,02 K | 297,36 / 297,79 K |

Lúc 17:05, phòng 43 của lượt thử **mát hơn 1,27 K**. Sau hai bước AHU 5 OFF, phòng này tăng từ 297,39 lên 298,65 K; phòng đối chứng giảm từ 298,66 xuống 296,48 K. Lượt thử kết thúc nóng hơn 2,17 K. Lượng gió tích phân từ log AHU 5 trong 10 phút đó xấp xỉ 0 so với 2.604 m³; trong giờ 16:15–17:15 là 6.028 so với 8.654 m³, giảm khoảng 30,3%. Hai bước ngay trước đó, kết thúc 17:00 và 17:05, lượt thử ON ở 5,557 và 1,196 m³/s, còn lượt gốc OFF. Chuỗi cho thấy hai lượt bật/tắt lệch nhịp.

Ở hai quyết định tại 17:05 và 17:10, PID của lượt thử thấy nhiệt độ trung bình trễ của nhóm lần lượt 296,34 K và 296,97 K, trong dải 294–297 K, nên ra OFF. PID-water gốc thấy 297,46 K và 297,75 K, trên ngưỡng 297 K, nên ra ON. Riêng phòng 43 của lượt thử đã nóng ở thời điểm ra lệnh, nhưng nhiệt độ trung bình mà PID đọc vẫn trong dải. AHU 5 bật lại ở bước kết thúc 17:20.

## Mốc lệch nhịp đầu tiên từ 05:30 đến 17:15

Quét 141 khoảng 5 phút từ hai bộ log đã ghép đủ 8.640 timestamp. Dùng `actuation.json` để đánh dấu ghi đè, so trạng thái ON/OFF và cạnh chuyển trạng thái, rồi đối chiếu 282 bit quan sát với quy tắc PID-water và ghi đè đã lưu. Mốc action là đầu khoảng, timestamp logger là cuối khoảng.

- **05:30–05:35 — lệch do ghi đè.** AHU 5 gốc OFF, lượt thử ON ở 0,734 m³/s với gió cấp 285 K. Đến bước 05:35–05:40, AHU 5 của lượt thử trả về OFF. Hai lượt đều OFF từ cuối 05:40 đến hết mốc 07:20. AHU khác vẫn có ghi đè đến hết bước 05:50–05:55.
- **07:20–07:25 — lệch tự nhiên đầu tiên sau cửa sổ ghi đè.** Cả hai đang OFF trước quyết định. PID-water gốc thấy trung bình nhóm phòng 297,00258 K, vừa vượt ngưỡng 297 K, nên bật AHU 5 ở 2,462 m³/s và gió cấp ghi log 292,76 K. Lượt thử thấy 296,98376 K, vẫn trong dải, nên AHU 5 giữ OFF, 0 m³/s. Cuối bước phòng 43 lần lượt 298,74 K và 299,66 K.
- **07:35–07:40 — lượt thử tự bật lần đầu**, muộn hơn 15 phút. Khi đó lượt gốc OFF. Đến 17:15 có 90/141 khoảng khác trạng thái ON/OFF, gồm cả bước ghi đè ban đầu; 71/141 khoảng khác chuyển trạng thái. Hai bước cuối quay lại mẫu gốc ON, thử OFF.

Đây là mốc lệch tự nhiên đầu tiên trong khoảng truy vết. Nhiệt độ phòng 43 đã chênh khoảng 0,00255 K trước 05:30, và ba AHU khác cũng được ghi đè ở bước đầu. Hai lượt có lịch sử khác nhau, nên log không cô lập được hiệu ứng nhân quả của riêng lần bật sớm AHU 5. Bằng chứng trực tiếp là hai bộ điều khiển thấy nhiệt độ trung bình nằm ở hai phía của cùng ngưỡng 297 K lúc 07:20.

Kiểm từ log đã lưu trả exit 0, wall 6.511 s và CPU tiến trình 6.109 s. Script `trace_ahu5_day.py` cùng CSV/JSON `ahu5-day-sequence-01` nằm trong thư mục bằng chứng riêng ở trên. Đóng góp Member B là thiết kế và xác minh phép truy vết sau thí nghiệm; Codex hỗ trợ script và biên soạn. B05/B06 OFF, holdout đóng.

### Đóng góp từng VAV lúc 07:20

Tại quyết định 07:20 ngày 14/12, hai policy dùng mẫu VAV chốt theo trạng thái vật lý 07:15, nằm trên dòng log 07:20. Lệnh gắn với bước 07:20–07:25. Dùng topology đã ghim để ánh xạ 10 VAV của AHU 5, đọc lại mẫu log qua cùng chuyển đổi float32 và normalization của source, rồi đối chiếu từng mẫu PID-water gốc với capture B03. Công thức đóng góp của mỗi VAV vào chênh lệch trung bình là (nhiệt lượt thử − nhiệt lượt gốc) / 10. Tổng đóng góp khớp chênh lệch trung bình trong sai số 1e-12 K.

| VAV | Phòng | Gốc (K) | Lượt thử (K) | Chênh lệch tại VAV (K) | Đóng góp vào trung bình (K) |
| --- | --- | ---: | ---: | ---: | ---: |
| VAV_44 | room_44 | 299,22592 | 299,19565 | −0,03027 | −0,00303 |
| VAV_43 | room_43 | 299,64355 | 299,61423 | −0,02933 | −0,00293 |
| VAV_36 | room_36 | 294,30991 | 294,28204 | −0,02786 | −0,00279 |
| VAV_35 | room_35 | 295,90482 | 295,87939 | −0,02542 | −0,00254 |
| VAV_40 | room_40 | 296,80820 | 296,79227 | −0,01593 | −0,00159 |
| VAV_41 | room_41 | 297,57785 | 297,56378 | −0,01407 | −0,00141 |
| VAV_39 | room_39 | 298,22272 | 298,21008 | −0,01263 | −0,00126 |
| VAV_38 | room_38 | 294,98865 | 294,97620 | −0,01245 | −0,00125 |
| VAV_42 | room_42 | 295,36075 | 295,34894 | −0,01181 | −0,00118 |
| VAV_37 | room_37 | 297,98346 | 297,97504 | −0,00842 | −0,00084 |

VAV_44 đóng góp nhiều nhất (−0,00303 K), kế đến VAV_43 và VAV_36. Ba VAV cùng đóng góp khoảng 46.5% mức giảm trung bình. Cả 10 VAV đều mát hơn ở lượt thử. Trung bình gốc cao hơn ngưỡng 297 K khoảng 0,00258 K, còn lượt thử thấp hơn 0,01624 K. Tại quyết định 07:15 cả hai OFF. Tại 07:20 và 07:25 lượt gốc ON, lượt thử OFF. Phân rã này định lượng đóng góp vào số trung bình tại một quyết định. Hiệu ứng riêng của từng VAV lên quỹ đạo nhiệt hay hiệu quả của B05 chưa được đo.

Kiểm từ log ngày 26/11/2026 trả exit 0, wall 5.519 s và CPU tiến trình 5.391 s. Bằng chứng riêng gồm script `attribute_ahu5_vavs.py` và CSV/JSON `ahu5-0720-vav-01`. Member B bổ sung phép phân rã theo VAV vào phân tích B05, với Codex hỗ trợ script và biên soạn. Không có bước mô phỏng mới. B05/B06 OFF, holdout đóng.

## Phạm vi kết luận và đóng góp

- Bằng chứng xác định nguyên nhân trực tiếp là lệch nhịp ON/OFF làm mất hai bước cấp gió lạnh ngay trước sự kiện. Ghi đè AHU 5 cuối cùng trong ngày chạy ở 05:30–05:35. Ghi đè cuối cùng của toàn bộ AHU kết thúc 05:55. Log không lượng hóa phần tác động tích lũy riêng của từng AHU từ sáng đến chiều.
- `ahu_supply_temps` là nhiệt độ được logger tính lại ở đầu AHU từ tín hiệu hồi gió khi ghi log. Khi AHU OFF, lưu lượng bằng 0. Log không chứa lưu lượng, nhiệt độ sau reheat hay công suất nhiệt riêng vào phòng 43, nên không lập cân bằng nhiệt phòng từ bảng này.
- Đóng góp Member B là thiết kế thí nghiệm chỉ đổi bit, kiểm bằng chứng ghép cặp, căn pha giữa action và cảm biến, truy vết regret tới vùng và giải thích quyết định OFF từ source. Codex hỗ trợ viết script kiểm và tài liệu. Hạ tầng mô phỏng, PID-water và công thức điểm kế thừa starter kit. Phần A Stage1 giữ attribution của Member A.
- Kiểm từ dữ liệu đã lưu trả exit 0, wall 5.588 s, CPU tiến trình 5.406 s. Chưa có worklog person-hours. Không chạy lại mô phỏng, B05/B06 OFF, holdout đóng.
- Bằng chứng riêng trong `artifacts/b05-precool-phoenix-20261126-01/room43-trace-01/`, gồm script, bảng từng 5 phút, JSON ghi hash nguồn, và ảnh Kaggle lưu riêng theo phạm vi bằng chứng.
