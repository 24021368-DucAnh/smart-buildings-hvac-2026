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

Ngày 26/11/2026, remote main là `6fb101e` và A Stage1 là `e2c9ae5`. A Stage1 có checkpoint local và hai ca chẩn đoán, chưa nằm trên main. Hồ sơ local ghi Safe PID-water pending lần cuối, chưa có xác nhận Kaggle độc lập. Hồ sơ TransferPolicy 0.41179 cũ chưa đủ version/SHA để xác nhận Safe. Chưa có base lock do A/C xác nhận. PID-water dùng làm mốc nghiên cứu.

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
max(0.001, 5% loss Base); comfort regret không tăng quá 5%. Đây là guardrails
cho thí nghiệm B05 tương lai, không phải luật Kaggle hay G1 đã phê duyệt.
Stage1 đang được đo theo kế hoạch riêng; không giả các ngưỡng nhận bổ sung giữa
lượt chạy là preregistration của lượt đó.

A/C xác nhận Base, SHA, config, feature flags và artifact Safe. B đối chiếu output plant từ Base đã khóa. B chỉ sở hữu discrete AHU/HWS và chỉ xem xét bật sớm. Nếu continuous không hỗ trợ ý định sưởi/làm mát, fallback về đúng action Base. Hook ngoài ownership cần C/A thống nhất trước.

Giả thuyết đề xuất là dự báo thiếu tiện nghi sau 30 phút giúp chọn thời điểm bật sớm tốt hơn lịch cố định. Mục tiêu offline là độ lệch khỏi dải comfort sau 6 bước dưới policy đã thu. Timestamp/nhãn tương lai chỉ dùng để chấm. History reset theo episode, tránh chồng cửa sổ qua biên. Đối chứng dự báo dùng persistence và giữ split theo tòa. Cờ quan sát `comfort_mode_soon` là trạng thái comfort tại t+60, không phải bộ đếm 30 phút. Comparator lịch cố định có thể bắt đầu 30 phút sau cạnh lên của cờ trong thời gian ngoài comfort, chỉ khi quan sát được cạnh và cờ còn đúng. Xác minh logic này trước khi tích hợp.

Contract tối thiểu: flag-off equality, chỉ đổi slot discrete được phép, action copy, shape/dtype/binary đúng, reset state theo episode, fail closed về Base nếu thiếu tín hiệu hoặc continuous không tương thích. Lịch cố định và forecast dùng cùng điều kiện hợp lệ và giới hạn thời gian.

## 3. B07, G2, G3

1. Smoke 288 bước kiểm tra wiring; full dùng `BASE`, `BASE+FIXED` và `BASE+B1` với A/C giữ nguyên, scenario giống nhau, full 8640 bước, run ID riêng, source/config pin. DEV-SMALL trước rồi generated-dev theo ngân sách. Báo paired mean loss, worst case, win/loss, comfort/energy/carbon, action counts và runtime.
2. G2 05/12: chọn B1 chỉ khi cải thiện paired loss so với Base và lịch cố định, có bằng chứng ngoài building train và đạt ngưỡng regression do nhóm chốt trước run. Thiếu bằng chứng thì B05 OFF. B06 vẫn tùy chọn sau B1.
3. G3 08/12: B kiểm tra khả năng tái lập và cùng nhóm khóa candidate. Chỉ mở holdout một lần sau khi nhóm quyết định. B09 09–11/12: sinh viên tự viết phương pháp, kết quả và giới hạn.

## Cấu trúc và bàn giao

- `team/B05_PLAN.md`: thứ tự, trách nhiệm, điều kiện dừng; `team/B05_READINESS.json`: receipt nhỏ.
- `team_tools/prestart_readiness.py` và `tests/test_prestart_readiness.py`: audit offline, dùng validator B03.
- `configs/benchmark_manifest.yaml` và `experiments/registry.csv`: dùng lại manifest, ghi kết quả mới với scope đếm cơ hội quan sát.
- `team/policy/`: chỉ bổ sung B1 ở bước 2 khi đủ điều kiện. Artifact thô giữ nội bộ.
