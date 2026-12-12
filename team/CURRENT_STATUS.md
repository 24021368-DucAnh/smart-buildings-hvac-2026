## 12/12/2026 — R31/M51 đã kiểm, không ưu tiên nộp

[Phân tích R31](research/nmindui_20261209/R31_RESEARCH.md) có đủ 10 lượt. Mean loss cao hơn R30 0,0348%. Giữ R04 làm chuẩn và R30/M50 là bản thăm dò ưu tiên hơn M51. Chưa ghi nhận điểm Kaggle mới.

## 12/12/2026 — R30/M50 đã kiểm đủ 25 lượt, giữ R04

[Đối chứng R30](research/nmindui_20261209/R30_RESEARCH.md) giảm mean loss DEV 0,9409% so R04 và 0,6671% so R20. Phoenix vượt ngưỡng tiện nghi, Fairbanks tăng loss so R28C. [M50](submission/experimental/Team3_R30_M50_20261212.ipynb) chỉ để nộp thử. Chưa có điểm M50. Mốc public đã biết của R20 là 0,00949.

## 12/12/2026 — R28/M48 và R28C/M48C là hai bản khác nhau

**Không nộp nguyên bản nào. Giữ R04.** [R28](research/nmindui_20261209/R28_TRACE.md)
giảm loss Denver 1,7038% so R27 nhưng tăng 0,0810% ở Phoenix. Đồng đội
đã ghép R26C với R27 thành [R28C](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/3597b26/team/research/nmindui_20261209/R28C_RESEARCH.md).
So R26C, Fairbanks giảm 0,3582% nhưng Denver tăng 1,4228%. Tiếp theo cần
kiểm riêng tác dụng bảo vệ phòng đang cần sưởi. Không cộng gain hai nhánh.

## 12/12/2026 — R27/M47, 15 lượt đã xác minh, giữ R04

[Đối chứng ba bản](research/nmindui_20261209/R27_COMPARISON.md). R27 giảm mean
loss 0,5012% so với R04 và 0,2262% so với R20, nhưng tăng phạt tiện nghi vượt
ngưỡng ở Denver và Phoenix. Bỏ Fairbanks thì R27 kém R20 0,2782%.
M47 chỉ để thăm dò. Mốc điểm R20 0,00949, chưa có điểm R27 được cung cấp.
Mục tiêu 0,00938 chưa đạt. Các ghi chú một ca bên dưới là lịch sử.

## 12/12/2026 — R27/M47 qua sàng lọc Fairbanks so với R20

**Giữ R04 làm chuẩn.** [R27/M47](submission/experimental/Team3_R27_M47_20261212.ipynb)
có thể nộp thăm dò. [Phân tích](research/nmindui_20261209/R27_RESEARCH.md)
và [JSON](research/nmindui_20261209/R27_RESULTS.json) xác minh 2 × 8.640 bước.
Loss giảm 0,39443%, phạt tiện nghi giảm 12,43% so với R20. Mới 1/5 ca,
chưa có điểm R27. Mốc công khai R20 0,00949, mục tiêu 0,00938.
Chưa thay controller mặc định. Các cập nhật cũ bên dưới là lịch sử.

## 12/12/2026 — R26/M46 bị loại ở Fairbanks

**KEEP_R04. Không nộp M46.** [Số liệu đối chứng](research/nmindui_20261209/R26_RESULTS.json)
và [phân tích](research/nmindui_20261209/R26_RESEARCH.md). Cặp chạy từ bc60571
đã xác minh 2 × 8.640 bước. Loss giảm 0,00655% so với yêu cầu 0,1%.
Phạt tiện nghi tăng 6,99843e-6, vượt trần 1e-6. Không chạy tiếp bốn ca.
Chưa có điểm R26. R20/M36 vẫn là mốc 0,00949. Các trạng thái trước đây là lịch sử.

## 12/12/2026 — R26/M46, giới hạn hoãn khởi động theo phản hồi

[Thiết kế và tiêu chí](research/nmindui_20261209/R26_RESEARCH.md). Nhánh này
từ R24 44c51de. R23Fast M45 ở nhánh codex/r23-runtime (ac854ae), khác R25 M45
đã loại. M43 timeout. R20/M36 0,00949 vẫn là điểm tốt nhất đã biết, mục tiêu
0,00938 chưa đạt. Giữ R04. Các trạng thái cũ bên dưới chỉ là lịch sử.

Nguồn 22e1346, opening_feedback.py, runner/evaluator R26 và builder M46.
42 tests đạt tại workspace và clone sạch, cùng notebook SHA-256
253d7d3e40ec2dcba6fed4636936f6f47dc36080be0279cf43f5bf1b43789171.
Control SHA-256 4234d7f0c94e125be3f7c4d327dc0e4d20f18a3127d61421529c0e7aedd9f1b1.
Bỏ bản dựng trước commit có nguồn chưa sạch. Chưa có đối chứng hay điểm R26 tại mốc đóng gói.
Codex hỗ trợ, thời gian người làm chưa biết. Chưa review độc lập.

Lệnh sàng lọc dùng Python 3.12 của dự án tại nhánh này, prefix mới cho mỗi lần.

```powershell
& $py -B -m team_tools.run_nmindui_r26 --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r26-fairbanks-20261212-01 --timeout-seconds 1800 --max-wall-seconds 3600
```

# Trạng thái thực — 11/12/2026, sau M29/DIB study

**KEEP_R04. Chưa có cải tiến leaderboard mới. Mục tiêu0.00938 chưa đạt.**

- R18: Fairbanks2016R04/R18 giống hệt, activation0; source occupancy đang pin không tạo delayedreturn-afterdeparture. Dừng, không Atlanta/full. Báo cáo bàn giao trước nằm trên codex/r18-takeover-evidence tại85800bf58ad5f10a0deef53b803e24db30de6e75, không merge nhánh đó vào đây.
- M29: uploaded executable khớp source local; storedgatewayoutput chỉAtlanta_2, không audit lại rawfullR15 hoặc deployedSHA. RawR04/R15 cũ sẽ không có và không còn là điều kiện nghiên cứu tiếp.
- New module Team3DirectionalBufferPolicy trênR04, branch codex/m29-realization-study/source456d49a275be032c892759f133481032c0eb3d3a: Fairbanks2016×3 complete/zero guards. Directional loss tăng0.053965754%; half-noise giảm0.211222164% nhưng comfortdelta+1.1398801715e-6 vượt1e-6. **Dừng cả hai; không tuning/Atlanta/full.**
- Original driver dừng sau R04 do kiểmroundoff quáchặt; giữ originalFAILED. Hai arm chưa chạy thực hiện đúng một lần, cùng frozen numericalsource, trong originalbudget; continuation và auditroundoff công khai riêng, không giả run liền mạch.
- M29 action-exact diagnostic và offlineforecastreplay không đủ additionaleligiblecoasts để triển khai calibration mới. Dự phòng horizon/regime-calibration là researchquestion chưa sẵn sàng controlcode; recovery-limitedvacancy vẫn blocked assumptions.
-77focusedtests pass2.67s; cleancheckout13checks pass1.18s không có generateddata; independent static/numeric reviews match. R04 baseline giữ nguyên; simulator/reward/officialevaluator không sửa.
- M35 experimental notebook: PREPARED_NOT_KAGGLE_VERIFIED / STOP_NO_PROMOTION. Đóng gói để review, không khuyến nghị nộp. Actualgateway/LB/full chưa chạy.
- Không có benchmark còn chạy ở mốc này. Holdout đóng; không submit/merge. Cùng NotionB dossier chưa ghi được do object_not_found; không tạo root trùng, không chờ người dùng cung cấp thêm.

Bằng chứng: [nghiên cứu và quyết định](report/M29_DIRECTIONAL_RESEARCH_20261211.md), [aggregateJSON](report/M29_DIRECTIONAL_EVIDENCE_20261211.json), [M35manifest](submission/experimental/DIB_M35_20261211/manifest.json).

Các dòng “đang chạy” trong hồ sơ R08/R10/R15 cũ là lịch sử. R08/R10 names trùng giữa branches: forecastmargin85a7433735972e4c6e5ff0be250314843c3f9583 và startupmargin3c08827017d81a00fd515ea88ad5baba689ac33b thuộc codex/r09-empty-confirm; không đồng nhất với anticipatoryboost/massprestart nhánh khác. Mọi gainreported chưa có rawaudit giữ đúng mức bằng chứng.

Codex hỗ trợ research/design/code/tests/execution/analysis/packaging. Không suy giờ công hoặc tác giả cá nhân A/B/C; nmindui và các phần nhóm kế thừa vẫn attribution riêng.
