# B05 — Kế hoạch triển khai và kiểm chứng

Tiếp nhận có chọn lọc từ commit local `a530376bc453dcbd17f8cd4be2720f8b9e448b14`
(AI-assisted Codex, clone nghiên cứu riêng). Script/tests và receipt lịch sử giữ
nguyên bytes; chỉ cập nhật kế hoạch này để khớp quyết định kỹ thuật mới.
Đã chạy lại readiness trong checkout hiện tại: số từng ca và toàn bộ input hashes
khớp receipt cũ. `base_status=NOT_LOCKED` trong receipt là trạng thái lịch sử;
PID-water `6fb101e` hiện là **Base đối chứng kỹ thuật**, G1 A/C vẫn chưa xác nhận.
Hoàn tất readiness không đồng nghĩa hoàn tất B05 controller.

## Mục tiêu và trạng thái

FINAL v2.1 đặt B05 sau B04 và yêu cầu Base chung đã khóa. B04 baseline và chẩn đoán đã merge tại `6fb101e`. Hai nghiên cứu nội bộ sau merge đã loại biến thể thời tiết và xác minh pha quan sát. Kế hoạch này bắt đầu ở B05 readiness. `enable_b` giữ OFF.

Tại snapshot 26/11/2026, main là `6fb101e` và A Stage1 `e2c9ae5` đã có đủ năm ca DEV-SMALL ở nhánh bàn giao. Ảnh người dùng ghi Safe PID-water V2 đạt 0,07414 và A Stage1 V2 đạt 0,04832. Hai notebook local đã được đối chiếu nguồn nhúng và giữ B05/B06 OFF. G0 còn thiếu đối chiếu artifact trên tài khoản, Base chung chưa được A/C khóa ở G1. PID-water là mốc nghiên cứu. [Bằng chứng điểm hiển thị và nguồn local](submission/STATUS_SUCCEEDED_20261126.json).

## 1. Preflight offline · B thực hiện ngay

- [x] Đọc đúng 5 episode B03 của DEV-SMALL từ corpus có sẵn. Kiểm hash receipt/arrays/metadata khớp B04, kiểm schema B03 và ghi run mới. Giữ nguyên train 1/2/4 và validation 5/7. Không đọc generated hoặc holdout.
- [x] Khóa cửa sổ kiểm chứng 30 phút (6 bước). Với mỗi lần quan sát chuyển từ ngoài sang trong comfort, kiểm tra 6 bước ngay trước đó. Cửa sổ xác định bằng dữ liệu tương lai chỉ dùng cho audit offline. Báo số cửa sổ bị cắt đầu episode hoặc không khớp cờ lịch. Dừng audit nếu observation lịch thiếu hoặc không hợp lệ.
- [x] Đếm riêng theo scenario: AHU-step OFF, OFF đi kèm setpoint nhiệt độ/áp suất ở mức lệnh thấp nhất, OFF có reheat dương hoặc damper vượt sàn, pump-step OFF và có AHU ON. Đây là độ phủ hành động và dấu hiệu điều kiện plant, chưa phải số lần chèn lệnh hợp lệ hay gain.
- [x] Đối chiếu source của cờ lịch, nhánh OFF PID-water, ngưỡng AHU và điều kiện reheat. Handoff cho A/C gồm lựa chọn Base hoặc fallback, và yêu cầu kiểm tra continuous đi kèm discrete.
- [x] Definition of Done: test hợp đồng audit, báo cáo 5 ca cùng hash, scope, wall/CPU, giới hạn. B05 OFF, không fit, không mô phỏng và không có control score.

## Kết quả preflight · 26/11/2026

Audit dùng đủ 5 ca DEV-SMALL của corpus PID-water B03, 22 cửa sổ mỗi ca. Cờ comfort-soon khớp trạng thái được quan sát sau 60 phút trên toàn bộ phần so được. Mỗi cửa sổ đủ 6 bước. Lịch cố định chỉ dùng quan sát đã có, khớp 132/132 bước mỗi tòa, không lệch bước nào trên 5 ca đã pin. AHU-step là một AHU trong một bước 5 phút.

| Ca | AHU-step OFF / toàn bộ | OFF có reheat > 0 | OFF có reheat > 0 và bơm ON |
| --- | ---: | ---: | ---: |
| Fairbanks | 238 / 528 | 209 | 137 |
| Denver | 1.134 / 1.188 | 826 | 338 |
| Phoenix | 792 / 792 | 82 | 0 |
| Atlanta | 974 / 1.056 | 0 | 0 |
| Singapore | 262 / 528 | 0 | 0 |
| Tổng | 3.400 / 4.092 | 1.117 | 475 |

Cả 3.400 AHU-step OFF có lệnh nhiệt độ và áp suất ở min. Source PID-water dùng nhánh OFF như vậy. Khi chuyển AHU sang ON, simulator vẫn áp sàn áp suất tối thiểu và có thể làm mát; AHU không trực tiếp gia nhiệt. Sưởi còn phụ thuộc VAV reheat, luồng khí và nước nóng. Không có lệnh reheat dương đi cùng AHU OFF trong hai tòa validation. Kết quả ủng hộ kiểm tra khả năng của tổ hợp lệnh trước khi thiết kế B1. Có 348 bước bơm OFF và không bước nào trong số đó có AHU ON. Các quan sát này chưa biết hành vi của A Stage1 hoặc Base đã khóa.

Đề xuất G1: dùng PID-water làm Base fallback nếu A/C chọn và xác nhận source/config. Giữ A Stage1 là candidate riêng. Xác nhận version/ID của Safe trên Kaggle. Với B1, mỗi chế độ heating/cooling phải có chứng cứ continuous phù hợp dưới chính Base đã khóa. Nếu chỉ bật discrete mà lệnh còn lại không tạo được chế độ mong muốn, giữ fallback và đưa yêu cầu phối hợp continuous cho C/A.

Tái tạo từ repo root với Python của nhóm và corpus B03 đúng hash. Chọn đường dẫn đầu ra mới.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -m team_tools.prestart_readiness <corpus-path> --output <new-report.json>
```

[Receipt preflight](B05_READINESS.json) ghi hash, SHA nền, phiên bản corpus, thời gian và số từng ca. Code audit do Codex hỗ trợ. Bản chạy 02 đo 2.01 giây wall và 1.94 giây process CPU. Bản 01 được giữ nội bộ. Lịch cố định đã được kiểm tra chéo bằng replay độc lập. Clone riêng không có generated data, dùng môi trường Python hiện có. Kiểm tra 5 test mới và toàn bộ 204 test + 34 subtest đều đạt, với 15 cảnh báo từ thư viện.

## Capability audit 26/11/2026

PID-water `6fb101e` và A Stage1 `e2c9ae5` giữ cùng lệnh AHU/HWS continuous và discrete trên 43.200 quan sát B03 phát lại theo thứ tự. Trong 660 bước prestart của 5 ca, cả hai có 3.400 AHU-step OFF ở min nhiệt độ/áp suất; A Stage1 có 1.994 AHU-step OFF mở reheat, so với 1.117 của PID-water. Trong số đó, bơm đang ON ở 514 và 475 AHU-step tương ứng. Đây là đầu ra trên lịch sử PID-water. Stage1 có thể tạo lịch sử khác khi tự chạy.

Hai trạng thái khởi tạo có kiểm soát ở Denver/Phoenix, mỗi biến thể chạy đúng một bước từ reset. Bật riêng AHU tạo 200 Pa và gió cấp 285 K. Phoenix có mức thay đổi công suất vùng so với action gốc lần lượt −5,62 kW và −14,19 kW cho PID-water và A Stage1. Ở Denver đang cần sưởi, bật AHU lại làm công suất vùng giảm 3,54 kW. Bật bơm riêng hoặc cùng AHU vẫn giữ chênh áp nước 0 bar, lưu lượng và nhiệt reheat bằng 0. Ca đối chứng A Stage1 đặt thêm chênh áp 20 bar để kiểm cơ chế, ghi nhận 10,61 kW tại dàn reheat và tăng 6,70 kW công suất vùng so với action gốc. Công suất vùng có cả nguồn nhiệt nội bộ, nên dùng chênh lệch ghép cặp; 20 bar chỉ là đầu vào đối chứng.

**Quyết định B05:** Loại bật sớm chỉ theo lịch nếu áp dụng chung cho mọi chế độ. Bật AHU có thể làm mát khi có nhu cầu và đủ luồng gió. Với sưởi, cần luồng gió, van reheat mở, nước nóng có lưu lượng và nhiệt từ dàn đủ bù tác dụng làm lạnh của gió cấp. Lệnh continuous không hỗ trợ thì giữ action gốc và phối hợp A/C. B05/B06 OFF, holdout đóng, chưa chấm điểm điều khiển 30 phút hay nghiệm thu G1/G2.

Bằng chứng riêng: `artifacts/b05-capability-audit-20261126-01/` có script Codex hỗ trợ, replay và 17 phép đo một bước. Mô phỏng 101,97 s wall / 99,52 s CPU; replay 47,98 s wall / 47,02 s CPU. Person-hours chưa có worklog.

## Thử làm mát sớm tại Phoenix

Thí nghiệm riêng ngày 26/11/2026 dùng PID-water `6fb101e` và đúng ca `building_train_4/phoenix_8`, 8.640 bước. Sau cạnh lên của `comfort_mode_soon`, chờ sáu bước rồi chỉ xét sáu bước trước comfort. Chỉ bật bit AHU đang OFF khi có ít nhất một vùng phục vụ trên 297 K, mọi vùng từ 294 K trở lên, reheat đóng và lệnh AHU ở mức min đã kiểm. Giữ nguyên continuous và bit bơm mà PID-water trả về trên cùng quan sát. Ngừng can thiệp khi điều kiện không còn đúng.

Replay PID-water cho 164 cơ hội bật theo AHU-step trên 50 bước. Smoke 288 bước khớp reward và nhiệt độ PID-water từng bước. Lượt đầy đủ xác minh 110 lần ghi đè AHU-step trong 33 bước, ở 9/22 cửa sổ; luồng gió 0,379–0,814 m³/s và nhiệt độ gió cấp 285 K trong log. Cả hai lượt đầy đủ khớp timestamp/occupancy. Baseline tái dùng là `base-20261125-214314-8640-building_train_4-pid_water`; hash summary/receipt khớp báo cáo Git `6fb101e`, với mức bằng chứng legacy tại lúc ghép báo cáo.

| Metric một ca | PID-water gốc | Thử bật AHU sớm |
| --- | ---: | ---: |
| Loss chính thức mỗi bước | 0.03024052 | 0.03025177 |
| Regret tiện nghi chuẩn hóa toàn ca | 412.9746 | 413.1685 |
| Chi phí năng lượng chuẩn hóa | 51.1507 | 51.0755 |
| Carbon chuẩn hóa | 16.3161 | 16.2953 |
| Regret 30 phút đầu sau vào ca, gộp 21 cửa sổ đủ log | 16.9077 | 16.8111 |

**Quyết định:** Loại biến thể này theo tiêu chí đã đặt trước. Regret đầu ca giảm nhưng regret cả ca và loss cùng tăng; loss tăng 0,0372%. Kết quả giới hạn ở một ca Phoenix dùng để phát triển; chưa đo độ ổn định giữa ca hoặc seed. B05/B06 OFF, holdout đóng.

Script thử và bằng chứng riêng ở `artifacts/b05-precool-phoenix-20261126-01/`. Thí nghiệm do Codex hỗ trợ, dùng evaluator chính thức. Lượt 8.640 bước một worker mất 511,234 s wall và 493,047 s CPU. Person-hours chưa có worklog.

### Phân rã regret Phoenix từ log

Ghép đủ 8.640 mốc. Chênh lệch regret của biến thể so với PID-water là −0,09657 trong 30 phút đầu, +0,29050 trong phần còn lại của giờ tiện nghi và 0 ngoài giờ, cộng thành +0,19393. Có 22 mốc vào ca nhưng mốc cuối trùng cuối lượt nên phần so 30 phút dùng 21 cửa sổ. Theo đồng hồ mô phỏng, tăng nhiều nhất ở 10:00–10:59 (+0,20470), 08:00–08:59 (+0,12137) và 17:00–17:59 (+0,12020).

Khôi phục đóng góp của 54 phòng từ log nhiệt độ đã căn thời điểm và mô hình occupancy cùng seed. Tổng occupancy và regret từng bước khớp log hai lượt. Phần do quá nóng thay đổi +0.31591, phần do quá lạnh -0.12198. Cả ca tăng nhiều nhất ở AHU 6 (+0,28602) và AHU 5 (+0,26970), với room_43 (+0,18362), room_48 (+0,07702) và room_45 (+0,06192) nổi bật. Kết quả mô tả nơi và lúc thay đổi, chưa xác định cơ chế điều khiển gây tăng regret.

Chi tiết theo giờ, mốc 5 phút và phòng lưu trong `artifacts/b05-precool-phoenix-20261126-01/`. Phân tích lại log bằng Codex hỗ trợ, không chạy bước mô phỏng mới. B05/B06 OFF, holdout đóng.

[Truy vết phòng 43 và AHU 5 trước 17:15](B05_PHOENIX_ROOM43_TRACE.md) ghi nguồn, phép kiểm, giới hạn và đóng góp Member B.

### Phạm vi bàn giao B05 trong phiên này

Tách ứng viên RULE làm mát cho PID-water đối chứng vào `team_tools/b05_precool.py`. Cửa sổ vẫn 6 bước nhân quả, chỉ mở khi quan sát được cạnh lịch. Đổi điều kiện nhu cầu từ một phòng vượt ngưỡng sang trung bình nhóm vượt ngưỡng làm mát của metadata, đồng thời giữ điều kiện không có phòng dưới ngưỡng sưởi, reheat đóng và continuous tương thích. Đây là giả thuyết dựa trên truy vết Phoenix, không tune trên validation. Mặc định OFF, thử riêng bằng Python, chưa đăng ký vào policy bản chính.

Xong phần kỹ thuật khi kiểm thử được reset, mặc định OFF, action tách bản sao, chỉ đổi bit AHU và fallback. Đối chiếu bằng replay B03 đã khóa, phân biệt cơ hội quan sát với hiệu quả điều khiển. Giữ lại kết quả Phoenix cũ và trạng thái G1/G2. Lượt mô phỏng mới và forecast nằm ngoài phép kiểm đã dùng cho bàn giao này.

### Kết quả bàn giao ứng viên RULE

Trạng thái **IMPLEMENTED_FOR_RESEARCH / VERIFIED_OFFLINE_REPLAY**. Lớp `PIDWaterPrecoolResearchPolicy` mặc định OFF. Trong thử nghiệm, chỉ truyền `enabled=True`, `action_names=env.action_names` và `verified_minimum_airflow=True` sau khi đã kiểm khả năng gió của đúng cấu hình. Thiếu tên hoặc sai vị trí thiết bị, thiếu điều kiện làm mát, dữ liệu không hợp lệ, reheat chưa đóng hoặc lệnh continuous không tương thích đều giữ action PID-water. Khi đổi action, trả bản sao hai mảng; chỉ bit AHU đi từ 0 sang 1. Lịch reset theo episode.

Nguồn PID-water `6fb101e` kế thừa starter kit Apache-2.0. Đóng góp của hạng mục Member B là luật làm mát từ truy vết Phoenix và phép kiểm hợp đồng trên log. Codex hỗ trợ thiết kế, viết code và kiểm thử. Rà soát độc lập phát hiện cần đối chiếu vị trí action với tên thiết bị thật, kiểm native reheat bằng 0 và kiểm toàn bộ bit với phép tính độc lập. Đã sửa và thêm ca kiểm vị trí bị đảo, thiếu tên và chênh áp không tương thích.

Replay đọc năm episode DEV-SMALL đã ghim của B03. Đối chiếu từng action PID-water với capture gốc, từng action khi OFF với PID-water, từng continuous khi ON và từng bit discrete với phép tính độc lập dựa trên tên thiết bị. Tất cả 43.200 bước khớp. Kết quả lượt cuối:

| Ca | Split B03 | Số bước có đổi bit | Số lần ghi đè AHU-step |
| --- | --- | ---: | ---: |
| building_train_1/fairbanks_1 | train | 0 | 0 |
| building_train_2/denver_8 | train | 6 | 6 |
| building_train_4/phoenix_8 | train | 6 | 30 |
| building_train_5/atlanta_6 | validation | 120 | 830 |
| building_train_7/singapore_6 | validation | 122 | 262 |

Phoenix giảm từ 164 cơ hội dưới điều kiện một phòng nóng trong bài thử trước xuống 30 dưới luật trung bình nhóm trên cùng lịch sử PID-water. Atlanta và Singapore vẫn có nhiều cơ hội kích hoạt. Đây là số vị trí action thay đổi trên đường chạy đã ghi, chưa chứng minh cải thiện comfort, loss hay transfer. Không dùng kết quả validation để sửa ngưỡng. Kết quả closed-loop Phoenix của biến thể cũ vẫn bị loại.

Tái chạy từ repo root với Python hiện có và output mới:

```powershell
.\.venv\Scripts\python.exe -B -m team_tools.b05_precool_replay data/generated/trajectories/b03-corpus-20261123-02 --output artifacts/b05-rule-replay-NEW.json
```

Receipt riêng `artifacts/b05-rule-replay-20261126-02.json`; một tiến trình, mỗi thư viện giới hạn một thread, wall 93.96 s và CPU 92.48 s, exit 0. Person-hours chưa có worklog. Kiểm hợp đồng trên bản sao mới của `32095b9` với ba tệp B05 đối chiếu hash, dùng Python đã cài, không có corpus: 21 test đạt. Toàn bộ repo: 250 test và 34 subtest đạt, 15 cảnh báo thư viện, wall 156,30 s. CPU của lượt kiểm thử không đo. Bản chính vẫn B05/B06 OFF, holdout đóng.

Ở mốc replay này còn thiếu so sánh full, kiểm sưởi và forecast 30 phút. Kết quả thực hiện được cập nhật ở các mục 27/11 bên dưới. G1/G2 chưa nghiệm thu.

### Chốt Base kỹ thuật và so sánh RULE vòng kín

Base kỹ thuật dùng chung để so sánh là official `pid_water` tại `6fb101e6932ba4c106c8d0d289ac8fe55a29abef`, constructor mặc định, evaluator stock, `configs/benchmark_manifest.yaml`, DEV-SMALL đủ 5 ca × 8.640 bước (300 giây/bước), 1 worker/thread, Python 3.12.10 và `uv.lock`. Policy A/B/C tùy chỉnh và B06 đều OFF. [Pin cấu hình kỹ thuật](../configs/base_technical.yaml). Trạng thái human G1 vẫn chờ A/C.

Kiểm lại năm ca từ 15 bộ run/summary lưu sẵn bằng assembler nghiêm ngặt, không chạy lại suite. DEV-SMALL mean PID-water 0,08769696, A cũ 0,05414362 và A Stage1 0,04495711. Stage1 thắng PID-water 4/5 và A cũ 3/5, song vẫn có ca giảm chất lượng và phần reset/copy/flag cần phối hợp trước tích hợp. Stage1 là ứng viên nộp riêng. Ảnh Kaggle ngày 26/11 ghi A Stage1 `e2c9ae5` V2 đạt Public Score 0,04832 so với Safe PID-water V2 0,07414, giảm 0,02582 (34,83%).

So ghép cặp đúng một ca Phoenix `building_train_4/phoenix_8`. BASE và FIXED lấy từ run đã khóa. RULE chạy chính thức mới, với code và helper lịch ghim SHA-256. Smoke 288 bước khớp PID-water trước can thiệp. Ba lượt đủ 8.640 bước, khớp cấu hình, môi trường đã ghi, timestamp và occupancy. RULE giữ nguyên continuous của PID-water tại cùng quan sát, chỉ bật bit AHU. Nhật ký xác nhận 15 lần đổi bit trong 4 bước, lần đầu tại bước 570.

| Biến thể | Loss một ca | Regret tiện nghi | Chi phí năng lượng chuẩn hóa | Carbon chuẩn hóa |
| --- | ---: | ---: | ---: | ---: |
| BASE | 0.03024052 | 412.97459 | 51.15071 | 16.31611 |
| FIXED | 0.03025177 | 413.16852 | 51.07555 | 16.29529 |
| RULE | 0.03023945 | 412.96456 | 51.13842 | 16.31195 |

RULE giảm loss 0,00356% so BASE và giảm regret 0,01003; đồng thời loss thấp hơn FIXED. Đạt tiêu chí tiếp tục nghiên cứu đã đặt cho ca Phoenix. Mức lợi nhỏ hơn nhiều so với ngưỡng 2% của suite và chưa có kết quả closed-loop ở bốn ca còn lại. Không đưa RULE vào bản nộp từ kết quả này.

Lượt RULE full exit 0, wall 688.784 s và CPU 655.625 s. So sánh và receipt riêng trong `artifacts/b05-rule-phoenix-20261126-01/`. Đóng góp Member B gồm khóa đối chứng, áp dụng luật và đo ghép cặp; Codex hỗ trợ script và kiểm. Person-hours chưa có worklog. B05/B06 OFF trong bản chính, holdout đóng, chưa có submission Kaggle mới.

### Ảnh chụp hồ sơ khi dừng lượt chạy · 26/11/2026

Đã xác minh 5 ca FIXED và 5 đối chứng PID-water đã ghim. RULE có 2 ca full. Dùng đủ 8.640 bước để tính loss từng ca, không gán điểm hoặc tính mean suite cho RULE khi thiếu ba ca.

| Ca | BASE loss | FIXED loss | RULE loss / trạng thái |
| --- | ---: | ---: | ---: |
| building_train_1/fairbanks_1 | 0.30178389 | 0.30178389 | INTERRUPTED |
| building_train_2/denver_8 | 0.04130806 | 0.04127603 | NOT_RUN |
| building_train_4/phoenix_8 | 0.03024052 | 0.03025177 | 0.03023945 |
| building_train_5/atlanta_6 | 0.03035139 | 0.03213284 | INTERRUPTED |
| building_train_7/singapore_6 | 0.03480091 | 0.03651982 | 0.03648676 |

Mean BASE 0.08769696, FIXED 0.08839287. FIXED thắng 1/5, thay đổi theo chiều cải thiện -0.7935%. Ca vượt giới hạn regression: building_train_5/atlanta_6.

B05 tiếp tục OFF. FIXED không đủ điều kiện để chọn cho bản nộp. RULE giảm nhẹ ở Phoenix và tăng ở Singapore; Atlanta/Fairbanks đã dừng, Denver chưa chạy full. Các lượt bị dừng giữ raw receipt và sidecar nguyên vẹn. Ở mốc 26/11 nhóm chưa chạy bù. Vòng 27/11 bên dưới tiếp tục ba ca còn thiếu.

Đóng góp Member B gồm thiết kế luật, kiểm contract, thử ghép cặp, truy vết tác động phòng/AHU và trình bày kết quả âm. Codex hỗ trợ code và phân tích. Bằng chứng closeout nằm trong `artifacts/b05-devsmall-suite-20261126-01/b05-closeout.json`.

### So sánh đủ năm ca DEV-SMALL · 27/11/2026

FIXED và RULE đều trượt bộ tiêu chí DEV-SMALL. Giữ B05 OFF.

Đối chứng PID-water ghim SHA `6fb101e` và mỗi ca chạy đủ 8.640 bước.
Tái dùng năm BASE, năm FIXED và hai RULE đã xác minh. Chạy tiếp đúng
RULE cũ ở Fairbanks, Denver và Atlanta với ID mới. Không đổi policy,
cấu hình hay tiêu chí. Lượt bị ngắt giữ nguyên như bằng chứng lịch sử.
Verifier kiểm SHA nguồn/cấu hình/summary, môi trường, timestamp, occupancy,
tính đồng nhất trước lần bật đầu và phản hồi lưu lượng ở mỗi lần bật.

| Ca | BASE loss | FIXED loss | RULE loss | Δ RULE − BASE | Bit AHU FIXED / RULE |
| --- | ---: | ---: | ---: | ---: | ---: |
| building_train_1/fairbanks_1 | 0,30178389 | 0,30178389 | 0,30178389 | 0,00000000 | 0 / 0 |
| building_train_2/denver_8 | 0,04130806 | 0,04127603 | 0,04126189 | −0,00004617 | 3 / 4 |
| building_train_4/phoenix_8 | 0,03024052 | 0,03025177 | 0,03023945 | −0,00000108 | 110 / 15 |
| building_train_5/atlanta_6 | 0,03035139 | 0,03213284 | 0,02972082 | −0,00063057 | 976 / 641 |
| building_train_7/singapore_6 | 0,03480091 | 0,03651982 | 0,03648676 | 0,00168585 | 433 / 428 |
| **Mean loss** | 0,08769696 | 0,08839287 | 0,08789856 | — | — |
| **Worst loss** | 0,30178389 | 0,30178389 | 0,30178389 | — | — |
| **Mean regret chuẩn hóa** | 572,4598 | 578,2462 | 574,1672 | — | — |
| **Mean chi phí năng lượng chuẩn hóa** | 899,5947 | 907,4792 | 901,7057 | — | — |
| **Mean carbon chuẩn hóa** | 1171,5344 | 1176,3541 | 1173,0105 | — | — |

- **FIXED** so với BASE mean tăng 0,7935%, thắng 1/5, regret đổi 1,0108% so BASE. Điều kiện giảm mean ≥2% trượt, thắng ≥3/5 trượt, worst không tăng đạt, giới hạn từng ca trượt, giới hạn regret từng ca trượt. Atlanta vượt cả mức tối đa của loss và mức tăng regret (+5,202%).
- **RULE** so với BASE mean tăng 0,2299%, thắng 3/5, regret đổi 0,2983% so BASE. Điều kiện giảm mean ≥2% trượt, thắng ≥3/5 đạt, worst không tăng đạt, giới hạn từng ca đạt, giới hạn regret từng ca đạt. Singapore tăng regret nhiều nhất (+4,370%). Không ca nào vượt giới hạn loss.

Phân rã chênh lệch loss RULE − BASE bằng log đã lưu. Các cột là
phần đóng góp vào loss toàn ca (mẫu số 8.640), cộng lại đúng delta
toàn ca. Mốc lịch dùng observation ở đầu bước và reward của bước đó.

| Ca | 30 phút trước ca | 30 phút đầu ca | Phần tiện nghi sau đó | Ngoài ca khác |
| --- | ---: | ---: | ---: | ---: |
| building_train_1/fairbanks_1 | 0,00000000 | 0,00000000 | 0,00000000 | 0,00000000 |
| building_train_2/denver_8 | 0,00000210 | 0,00001228 | −0,00005973 | −0,00000083 |
| building_train_4/phoenix_8 | 0,00000121 | −0,00000367 | 0,00000138 | 0,00000000 |
| building_train_5/atlanta_6 | −0,00007359 | 0,00000010 | −0,00055498 | −0,00000210 |
| building_train_7/singapore_6 | −0,00002055 | −0,00009213 | 0,00183525 | −0,00003672 |

JSON kết quả, bảng phân rã đủ comfort/chi phí/carbon và hai verifier
trong `artifacts/b05-devsmall-suite-20261126-01/`. SHA256 kết quả đủ
ca sau khi áp đúng ngưỡng regret riêng từng ca là
`73fbf1bdc7a537634f1f4a4b5b10dfbe01474ef69a83c7f4e7f3be5a39183d0a`.
Bản đối chiếu đầu chỉ áp ngưỡng regret gộp nên đánh giá sai một mục của FIXED.
Bản v2 giữ nguyên số mô phỏng, tính lại theo log khi có người và giữ kết luận OFF.
Tổng ba lượt mới dùng 0,4476 CPU core-hours, wall điều phối song song
698,85 giây. Person-hours chưa có worklog. Member B sở hữu thiết kế
đối chứng và quyết định thí nghiệm. Codex hỗ trợ điều phối, xác minh
và phân rã log. B05/B06 OFF, holdout đóng, chưa có điểm Kaggle B05.

## 2. Thiết kế B1 · Sau khi nhóm khóa Base

Quyết định tiếp nhận 26/11: triển khai theo **kiểm tra tổ hợp lệnh → lịch cố định
30 phút → luật thiếu tiện nghi hiện tại → dự báo có điều kiện**. Nội dung dự báo
bên dưới là hướng nghiên cứu sau luật. Chưa có căn cứ bật Ridge 5 phút B04 vào
controller hoặc xem nó là mô hình 30 phút. Forecast chỉ tiến tiếp khi có lợi hơn
persistence/luật ở cả hai tòa validation và sau đó có ablation closed-loop.

Luật dự kiến tổng hợp thiếu nóng/lạnh theo AHU (p90, theo dõi thêm zone tệ nhất),
ngưỡng chỉ chọn trên train và khóa trước run; không chọn ngưỡng từ validation.
Không đổi continuous của A/C. Thiếu hỗ trợ chế độ vật lý thì trả action Base.

Ngưỡng nội bộ trong đề án do user cung cấp: giảm mean ít nhất 2% so với đối chứng
mạnh nhất; thắng >=3/5; worst case không tăng; mỗi ca regression không quá
max(0.001, 5% loss Base); occupied comfort regret từng ca không tăng quá 5%. Đây là guardrails
cho thí nghiệm B05 tương lai, không phải luật Kaggle hay G1 đã phê duyệt.
Stage1 đang được đo theo kế hoạch riêng; không giả các ngưỡng nhận bổ sung giữa
lượt chạy là preregistration của lượt đó.

A/C xác nhận Base, SHA, config, feature flags và artifact Safe. B đối chiếu output plant từ Base đã khóa. B chỉ sở hữu discrete AHU/HWS và chỉ xem xét bật sớm. Nếu continuous không hỗ trợ ý định sưởi/làm mát, fallback về đúng action Base. Hook ngoài ownership cần C/A thống nhất trước.

Giả thuyết đề xuất là dự báo thiếu tiện nghi sau 30 phút giúp chọn thời điểm bật sớm tốt hơn lịch cố định. Mục tiêu offline là độ lệch khỏi dải comfort sau 6 bước dưới policy đã thu. Timestamp/nhãn tương lai chỉ dùng để chấm. History reset theo episode, tránh chồng cửa sổ qua biên. Đối chứng dự báo dùng persistence và giữ split theo tòa. Cờ quan sát `comfort_mode_soon` là trạng thái comfort tại t+60, không phải bộ đếm 30 phút. Comparator lịch cố định có thể bắt đầu 30 phút sau cạnh lên của cờ trong thời gian ngoài comfort, chỉ khi quan sát được cạnh và cờ còn đúng. Xác minh logic này trước khi tích hợp.

Contract tối thiểu: flag-off equality, chỉ đổi slot discrete được phép, action copy, shape/dtype/binary đúng, reset state theo episode, fail closed về Base nếu thiếu tín hiệu hoặc continuous không tương thích. Lịch cố định và forecast dùng cùng điều kiện hợp lệ và giới hạn thời gian.

### Dự báo 30 phút offline · 27/11/2026

**Mục tiêu.** Kiểm tra trên đúng thời điểm có thể bật AHU xem dự báo sau sáu
bước chọn nhu cầu làm mát tốt hơn RULE dựa vào nhiệt độ hiện tại hay không.

**Đầu vào và xử lý.** Dùng năm episode PID-water B03 đã ghim hash, fit Ridge
alpha 1 trên train Fairbanks/Denver/Phoenix, đo riêng Atlanta và Singapore.
Mỗi dòng là một AHU tại một bước trước vào ca, đang OFF, lệnh nhiệt độ/áp suất
gió ở min, không mở reheat và không có vùng dưới ngưỡng sưởi. Khớp số bit
RULE từ replay độc lập trước khi tính nhãn. Năm đầu vào chỉ dùng đến thời điểm
ra quyết định, gồm biên nhiệt độ AHU, thay đổi nhóm trong 5 và 30 phút, chênh
lệch với ngoài trời và thay đổi nhiệt độ ngoài trời 30 phút. Nhãn là nhiệt độ
trung bình nhóm so với setpoint làm mát khi có người tại t+6 trên quỹ đạo gốc.
Đối chứng persistence giữ nguyên biên nhiệt độ, ngưỡng 0 K cho đúng quyết định
RULE trên cùng tập cơ hội. Trước khi chạy, điều kiện đi tiếp ở **cả hai** tòa là
giảm MAE ít nhất 2%, giảm lỗi cân bằng giữa hai lớp và không tăng số bật nhầm
hoặc bỏ sót.

| Tòa validation | AHU-step | MAE persistence → Ridge (K) | Lỗi cân bằng | Bật nhầm | Bỏ sót |
| --- | ---: | ---: | ---: | ---: | ---: |
| Atlanta | 934 | 0,727 → 0,808 | 45,64% → 48,80% | 325 → 373 | 41 → 8 |
| Singapore | 251 | 1,169 → 2,343 | 50,00% → 49,28% | 126 → 102 | 0 → 22 |

**Quyết định.** Ridge này không qua điều kiện tiến vào mô phỏng. Train chỉ có
170 AHU-step đủ điều kiện, trong đó 164 từ Phoenix, 6 từ Denver và 0 từ
Fairbanks. Độ phủ train lệch về Phoenix, cần lưu ý khi đọc khả năng chuyển
sang tòa khác. Kết quả chỉ đánh giá dự báo nhiệt độ trung bình dưới policy gốc.
Các nhãn không đo mức làm mát, chi phí hay regret sau khi đổi lệnh; mô hình
p90, pin Base G1 và nghiệm thu G2 chưa được kết luận từ phép đo này.

Kế hoạch đã khóa, script và số đầy đủ trong
`artifacts/b05-horizon30-20261127-01/`. SHA256 của `result.json` là
`08bd4fc3dce6b8060abb6e348a4bb3b0fbdfffb52f358afd99931cf770f043b0`.
Wall 0,744 giây, CPU tiến trình chưa đo, 0 bước mô phỏng mới.
Member B dùng đối chứng và split theo tòa để giới hạn kết luận. Codex hỗ trợ
thiết kế phép đo, viết script, chạy và kiểm kết quả. B05/B06 OFF, holdout đóng.

### Sưởi sớm khi PID-water đã cấp áp nước · 27/11/2026

Thí nghiệm 0 bar ở trên cho biết bật bơm bằng discrete không tự cấp áp.
Vòng này tìm điều kiện khác trong hai ca train: PID-water đã bật bơm, lệnh
áp nước dương, AHU mục tiêu đang OFF, có VAV dưới 294 K mở reheat và không
vùng nào thuộc AHU đó quá 297 K. Replay đúng trạng thái, action và quan sát
PID-water từ reset. Mỗi cặp chỉ đổi một bit AHU ở t. Lượt theo dõi đến t+2
dùng chung action PID-water đã lưu tại t+1 để đo riêng ảnh hưởng của xung t.

| Ca, mốc quyết định | AHU-step đủ điều kiện / 8.640 bước | AHU thử | Lưu lượng gió khi ON (m³/s) | Δ nhiệt dàn (kW) | Δ công suất vùng lạnh (kW) | Δ nhiệt kế vùng lạnh t+2 (K) |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Fairbanks, 02/01 05:30 | 137 | AHU 1 | 2,067 | +54,376 | +32,542 | +4,806 |
| Denver, 06/11 05:35 | 107 | AHU 2 | 2,512 | +67,863 | +43,115 | +5,880 |

Áp nước giữ 20 bar và lưu lượng nước toàn hệ ghi nhận không đổi giữa hai vế.
Lượt đầu thấy cảm biến t+1 trùng nhau dù công suất vùng lạnh đã đổi. Vòng
xác minh giữ hai mốc cũ và đo thêm t+2 vì source ghi cảm biến trước bước cập
nhật trường nhiệt. Hai mốc này xác nhận cơ chế có thể sưởi bằng một bit AHU
khi continuous gốc đã cấp nước áp dương, nên thử pilot ghép cặp trước khi
xem xét lợi ích toàn ca. Mức tăng 4,8–5,9 K sau một xung là kết quả tại hai
trạng thái mô phỏng đã chọn. Chưa có căn cứ khái quát sang mọi vùng hoặc
đánh giá độ hợp lý ngoài nhà thật.

Bằng chứng nội bộ `artifacts/b05-heating-existing-pressure-20261127-01/`
và `-02/`. SHA256 kết quả lượt t+2
`f08c2830792c544cdd118c64ffae6f75b10848ee9a99aa91c44a4daeaaade7e9`.
Lượt t+2 wall 79,26 giây, CPU 76,91 giây. Member B xác minh điều kiện
discrete-only giữ continuous, Codex hỗ trợ replay, đo và đối chiếu pha.
B05/B06 OFF, holdout đóng.

### Pilot xung sưởi 5 phút trong hai ca train · 27/11/2026

**Mục tiêu và đầu vào.** Đo xem sưởi được tại một trạng thái có giúp giảm loss
và thiếu tiện nghi khi policy tự chạy tiếp hay không. Dùng cùng SHA PID-water,
cùng cấu hình/seed và 1.440 bước đầu ở Fairbanks, Denver. Phép so lấy đoạn
cùng mốc từ BASE và RULE full đã xác minh. Hai đối chứng bằng điểm trong
cả hai đoạn này. Mức đi tiếp đã khóa trước là có xung thật, không tăng loss
ở từng ca, giảm regret 30 phút đầu ca ở cả hai và giảm loss gộp ít nhất 0,5%.

**Xử lý.** Giữ logic làm mát RULE. Nếu không có lệnh làm mát sớm, chỉ cho bật
một AHU mỗi bước và mỗi AHU chỉ nhận một xung trong cửa sổ. Chọn AHU có mức
thiếu sưởi trung bình lớn nhất trong nhóm đủ điều kiện như phép thử sưởi ở
trên. Giữ nguyên bơm và mọi lệnh continuous. Dùng evaluator chính thức ở chế
độ đo đoạn đầu. Kiểm input trước/sau, 1.440 timestamp/occupancy, log khớp
BASE trước lần bật đầu, đúng bit và có lưu lượng tại mỗi xung thử.

| Ca train | Xung sưởi | Loss đối chứng → pilot | Δ loss | Regret trong 30 phút đầu ca |
| --- | ---: | ---: | ---: | ---: |
| Fairbanks | 9 | 0,31412687 → 0,31693706 | +0,895% | 15,8871 → 16,7766 |
| Denver | 11 | 0,06427148 → 0,06394709 | −0,505% | 8,0548 → 7,6713 |

**Kết quả và giới hạn.** Loss gộp tăng 0,657%. Dừng biến thể xung này sau pilot.
Fairbanks tăng 6,838 đơn vị regret chuẩn hóa cả đoạn. Log cho thấy phần tiện
nghi sau 30 phút đầu tăng 6,237. Hai sáng 04–05/01, mức thiếu sưởi trung bình
toàn vùng trong 30 phút đầu tăng lần lượt 0,408 K và 0,324 K. Chỉ số toàn
vùng này không dùng trọng số occupancy. Số liệu định vị phần suy giảm, chưa
chứng minh AHU hoặc vòng điều khiển nào gây ra suy giảm. Không dùng điểm
prefix làm điểm DEV-SMALL hoặc Kaggle.

Bằng chứng `artifacts/b05-heat-pulse-pilot-20261127-01/` gồm kế hoạch,
source, hai receipt, kết quả ghép cặp, phân rã theo ngày/pha và SHA.
[Kê khai đóng góp và thời gian](B05_WORKLOG.md).

### Lý do giữ action BASE và thời gian suy luận

Replay đúng 43.200 quan sát của năm ca. Kiểm action continuous khớp từng
giá trị và xác nhận số bit AHU khớp replay trước. Trong 660 bước mở cửa sổ
30 phút, mỗi AHU-step được gán lý do đầu tiên theo thứ tự điều kiện của RULE.
Các nhóm dưới đây không chồng lặp. Các trường hợp dữ liệu/mapping không hợp lệ
được kiểm ở unit test, không xuất hiện trong replay này.

| Kết quả trong cửa sổ prestart | AHU-step |
| --- | ---: |
| BASE đã bật | 692 |
| Lệnh nhiệt độ/áp suất gió chưa ở min | 0 |
| Có lệnh mở reheat | 1.117 |
| Có vùng dưới ngưỡng sưởi | 877 |
| Trung bình nhóm chưa quá ngưỡng làm mát | 278 |
| Bật thêm AHU | 1.128 |

Ngoài cửa sổ có 42.540 bước. Trong cửa sổ có 406 bước không đổi bit AHU nào.
Đây là số trên quỹ đạo ghi sẵn của PID-water. Tác động của hành động lên
quỹ đạo trong mô phỏng có thể làm số lần bật thay đổi.

Đo toàn bộ `get_action` của PID-water + RULE ở một tiến trình, một thread.
Median 0,173 ms, p95 0,316 ms,
p99 0,428 ms, cao nhất quan sát 3,497 ms.
Phép đo không gồm bước simulator, I/O và kiểm assertion; số lớn nhất là giá
trị đo được trên máy này. Chưa đo trên server Kaggle.

Mỗi ca và SHA nguồn ở `artifacts/b05-latency-fallback-20261127-01/result.json`.
SHA256 `1052b145514fb2eddf0811f3d826a58152e97bfe0f3ea9834aaaf380438e7662`.

### Regret theo vùng từ log của cả năm ca

Đối chiếu lại BASE, FIXED và RULE bằng log 8.640 bước, metadata VAV,
lịch nhiệt độ và occupancy cùng seed. Quy đổi nhiệt độ về đúng thời điểm
reward. Cộng regret từng vùng có trọng số occupancy thành regret của tòa.
Phép tái dựng khớp từng bước ở 8.639 mẫu có bản ghi nhiệt độ kế tiếp trên
mọi lượt. Mẫu cuối vẫn dùng tổng regret từ log và có cột phần chưa quy về
vùng. Bảng dùng chênh lệch chuẩn hóa toàn ca, số dương là xấu hơn BASE.

| Ca | Δ regret FIXED | Δ regret RULE | Vùng tăng nhiều nhất trong RULE |
| --- | ---: | ---: | --- |
| fairbanks_1 | 0,000 | 0,000 | Không tăng |
| denver_8 | −0,256 | −0,644 | `room_31` (ahu_4), +0,050 |
| phoenix_8 | 0,194 | −0,010 | `room_49` (ahu_6), +0,027 |
| atlanta_6 | 14,954 | −4,521 | `room_43` (ahu_5), +1,859 |
| singapore_6 | 14,040 | 13,712 | `room_21` (ahu_3), +6,059 |

Ở Singapore, room_21 và room_18 thuộc AHU 3 tăng lần lượt 6,059 và
5,124 đơn vị regret. Cả hai đều tăng phần dưới và trên dải nhiệt.
Ở Atlanta, tổng regret RULE giảm nhưng room_43 và room_76 vẫn tăng.
Kết quả xác định vùng và loại vi phạm để đọc lại log. Chưa tách được tác
động của từng lệnh hoặc chứng minh quan hệ nhân quả cho từng vùng.

Bảng chi tiết từng vùng, phần chênh mẫu cuối, script và hash ở
`artifacts/b05-room-regret-devsmall-20261127-01/`.
SHA256 kết quả `10f9d236cb46c55c90d4163864bf0125bd59f55ea3a8d0673599b8bdab2db085`. Không chạy thêm bước mô phỏng.

## Quyết định kỹ thuật hiện tại và điều kiện mở vòng tiếp

Giữ PID-water làm đối chứng kỹ thuật và B05/B06 OFF trong bản chính.
Kết thúc các biến thể đã thử ở đúng ngưỡng dừng của chúng: FIXED và RULE
trượt mean loss full, Ridge không qua dự báo offline, xung sưởi không qua
pilot train. Không tính generated-dev hoặc holdout vào các kết luận trên.

Chờ A/C xác nhận policy nền, full SHA, cấu hình, lệnh continuous và vai trò
composer ở G1. Nếu nền hoặc khả năng phối hợp thay đổi, đối chiếu replay
cùng input trước, ghi lại cả nhánh sưởi và làm mát có khả năng thực thi, rồi
đặt ngưỡng và chạy ghép cặp theo B07. Nhóm chốt G2 bằng hồ sơ thử nghiệm
và ký kết luận chọn module hoặc giữ OFF. [Nhật ký và bằng chứng](B05_WORKLOG.md).

## 3. B07, G2, G3

1. Smoke 288 bước kiểm tra wiring; full dùng `BASE`, `BASE+FIXED` và `BASE+B1` với A/C giữ nguyên, scenario giống nhau, full 8640 bước, run ID riêng, source/config pin. DEV-SMALL trước rồi generated-dev theo ngân sách. Báo paired mean loss, worst case, win/loss, comfort/energy/carbon, action counts và runtime.
2. G2 05/12: chọn B1 chỉ khi cải thiện paired loss so với Base và lịch cố định, có bằng chứng ngoài building train và đạt ngưỡng regression do nhóm chốt trước run. Thiếu bằng chứng thì B05 OFF. B06 vẫn tùy chọn sau B1.
3. G3 08/12: B kiểm tra khả năng tái lập và cùng nhóm khóa candidate. Chỉ mở holdout một lần sau khi nhóm quyết định. B09 09–11/12: sinh viên tự viết phương pháp, kết quả và giới hạn.

## Cấu trúc và bàn giao

- `team/B05_PLAN.md`: thứ tự, trách nhiệm, điều kiện dừng; `team/B05_READINESS.json`: receipt nhỏ.
- [Notebook nghiên cứu](../notebooks/B_research.ipynb): mục B05 tính lại kết luận trên năm ca từ số tổng hợp đã ghim. Chạy được khi thiếu corpus.
- `team_tools/prestart_readiness.py` và `tests/test_prestart_readiness.py`: audit offline, dùng validator B03.
- `configs/benchmark_manifest.yaml` và `experiments/registry.csv`: dùng lại manifest, ghi kết quả mới với scope đếm cơ hội quan sát.
- `team/policy/`: chỉ bổ sung B1 ở bước 2 khi đủ điều kiện. Artifact thô giữ nội bộ.
