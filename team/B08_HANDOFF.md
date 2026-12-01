# B08 — Hồ sơ Member B

**Quyết định B07 ngày 01/12/2026.** Giữ Stage1 V2 làm bản chính, giữ đúng
ComposerV3 gốc làm ứng viên thử nghiệm. Loại biến thể bỏ trần áp suất khi
sưởi khỏi gói nộp. B05/B06 OFF, holdout đóng, chưa submit ComposerV3.
Kết luận này thuộc phần kỹ thuật của B. G1/G2/G3 vẫn chờ xác nhận nhóm.

## Kết quả nhóm cần rà

| Bộ đối chứng, 8.640 bước mỗi lượt | Loss đối chứng → ứng viên | Regret đối chứng → ứng viên |
| --- | ---: | ---: |
| DEV-SMALL, 5 ca, V2 → Composer gốc | 0,04495711 → 0,04138048, giảm 7,96% | 2.037,23 → 1.878,41, giảm 7,80% |
| Generated-dev Atlanta, V2 → Composer gốc | 0,03451447 → 0,03450975 | 248,24220 → 248,20288 |
| Generated-dev Fairbanks, V2 → Composer gốc | 0,12479655 → 0,12116730 | 1.578,06610 → 1.532,76362 |
| Generated-dev Fairbanks, Composer gốc → bỏ trần nhánh sưởi | 0,12116730 → 0,12106586 | 1.532,76362 → 1.520,60025 |

Ở Fairbanks, bỏ trần nhánh sưởi chỉ giảm 0,084% loss so với Composer gốc,
nhưng tăng 7,90% chi phí năng lượng chuẩn hóa và 3,44% carbon. Room 104 có
đợt dưới ngưỡng liên tục dài nhất giảm từ 480 xuống 195 phút. Độ-giờ thiếu
nhiệt của phòng lại tăng 57,33 → 80,03 K·giờ trong toàn ca. Trong cửa sổ
06:10–14:10 ngày 29/03/2023 theo giờ mô phỏng, AHU 11 ON liên tục ở hai bản,
lưu lượng trung bình tăng 2,860 → 3,471 m³/s. Giữ cấu hình Composer gốc.
Kết quả thuộc một tòa lạnh. Chưa suy ra điểm Kaggle hoặc hiệu ứng trên
tòa khác.

## Phần B đã bàn giao

- B03 có corpus gốc 6 lượt và 51.840 transition. Pilot thu phản ứng có 12 lượt
  và 13.824 transition. Corpus, model và log cả episode giữ local.
- B04 hoàn tất đối chứng offline, giữ Ridge offline. B05 FIXED/RULE trượt
  tiêu chí trên 5 ca và giữ OFF. B06 chỉ có pilot sandbox trong đánh giá
  Gemini. Xem [hồ sơ OFF](B05_WORKLOG.md).
- B07 giữ receipt, thống kê phòng và CSV cửa sổ 8 giờ trong `evidence/`.
  Đo độ-giờ và thời gian theo phòng dùng 8.639 bước vì mẫu nhiệt độ sau
  bước cuối không có trong log. Loss và regret toàn ca dùng đủ 8.640.
- B08 gồm Git bundle, ảnh chụp các tệp B thay đổi local, notebook, mã nguồn,
  input generated-dev của đúng hai ca, driver và hướng dẫn tái lập.
- B đóng góp dữ liệu, đối chứng, audit lệnh/phòng và hồ sơ. Codex hỗ trợ
  viết công cụ, chạy và kiểm chứng. PID-water/simulator Apache-2.0 từ
  starter kit `1fb75606`. Stage1 V2 kế thừa A `e2c9ae5`. ComposerV3 từ
  gói Gemini, phần điều khiển thiết bị trung tâm thuộc phạm vi C.
  Giờ công cá nhân chưa xác nhận. Thời gian wall/CPU ghi ở từng receipt.

## Còn chờ A/C và nhóm

| Ai | Việc cần xác nhận |
| --- | --- |
| **A** | Xác nhận SHA và hợp đồng VAV dùng khi ghép bản phát hành. Nhánh A có `f043f06` chuẩn bị tích hợp/ML, benchmark và notebook trong gói vẫn dùng đúng bản đã ghim. |
| **C** | Rà điều khiển áp suất AHU, bật/tắt bơm và SAT guard từ kết quả từng phòng. Xác nhận notebook/version sẽ dùng khi nộp, đối chiếu ID của submission hiện có nếu hoàn tất G0. |
| **A/B/C** | G1 xác nhận Base chung, G2 xác nhận B05/B06 OFF và quyết định với ComposerV3, G3 freeze bản phát hành trước khi quyết định về holdout. |

Ảnh Public của V2 ghi 0,04832. Chưa có điểm ComposerV3 trên Kaggle.
Hồ sơ được đưa lên nhánh review. Merge vào `main` và xác nhận G1/G2/G3 vẫn chờ nhóm.

## Rà trên GitHub

- [Bảng DEV-SMALL từng ca](b08_evidence/composer_dev_small.csv), [Atlanta](b08_evidence/generated_atlanta.json) và [Fairbanks](b08_evidence/generated_fairbanks.json).
- [Thống kê phòng lạnh](b08_evidence/fairbanks_cold_rooms.json), [truy vết Room 104](b08_evidence/room104_trace.json), [ablation trần áp suất](b08_evidence/heat_cap_ablation.json) và [so sánh Room 104 sau ablation](b08_evidence/heat_cap_room104.json).
- [Notebook ComposerV3](../artifacts/composer-v3-c-review-20261129-01/Team3_ComposerV3_C_Review.ipynb), [kiểm chứng replay](b08_evidence/notebook_verification.json), [rà thiết bị trung tâm](b08_evidence/plant_review.md) và [kiểm chứng bản clone sạch](b08_evidence/clean_reproduction.json).

Nhánh review có driver benchmark và mã policy đã ghim. Có thể chạy DEV-SMALL
bằng driver bên dưới với input của repo. Hai ca generated-dev cần thêm input
từ ZIP bàn giao nội bộ, và bước replay B03 cần corpus tương ứng. Các bản tóm
tắt trên Git xuất phát từ lượt chạy đã lưu. Hash log trong các bản tóm tắt dùng
để đối chiếu dữ liệu gốc lưu nội bộ. Notebook ablation chỉ dùng để tái lập.

## Rà và tái lập từ ZIP bàn giao nội bộ

1. Chạy `python verify_package.py` trong thư mục giải nén để kiểm mọi hash, điểm
   ghép cặp, trạng thái OFF và bằng chứng về cấu hình ablation.
2. Clone repo và import bundle trên nhánh review riêng. Tại root repo mới,
   chạy các lệnh sau. Thay đường dẫn bundle bằng đường dẫn gói vừa giải nén.

   ```powershell
   git fetch <path-to-bundle> refs/heads/codex/b-stage1-audit-20261126:refs/heads/review/member-b-b08
   git switch review/member-b-b08
   git rev-parse HEAD
   ```

   HEAD mong đợi `b1ecb45f0c65e687afb711c790727270b9558000`. Bundle yêu cầu
   lịch sử có `6fb101e6932ba4c106c8d0d289ac8fe55a29abef`, đã nằm trên main.
   Sao chép nội dung `workspace/` vào checkout review này. Các tệp overlay
   được liệt kê trong manifest, nên rà diff trước khi ghép vào nhánh nhóm.
3. Dùng Python 3.12.10 và dependencies theo `uv.lock`. Từ root checkout
   chạy lệnh dưới đây trong PowerShell. `artifacts/` trong workspace chứa
   driver và input mã. Các decision lịch sử nằm riêng ở `evidence/`; driver
   ghi kết quả mới vào những thư mục workspace này.

   ```powershell
   $env:PYTHONPATH = (Get-Location).Path
   uv sync --locked --python 3.12.10
   .\.venv\Scripts\python.exe -m pytest -q tests/test_dataset.py tests/test_collector_preflight.py tests/test_submission_checkpoint.py
   .\.venv\Scripts\python.exe artifacts/b07-composer-v3-20261129-01/run_standard_b07.py pilot
   .\.venv\Scripts\python.exe artifacts/b07-composer-v3-20261129-01/run_standard_b07.py full
   .\.venv\Scripts\python.exe artifacts/generated-composer-v3-20261129-01/run_pair.py
   .\.venv\Scripts\python.exe artifacts/generated-composer-fairbanks-20261201-01/run_pair.py
   .\.venv\Scripts\python.exe artifacts/generated-composer-fairbanks-20261201-01/check_cold_rooms.py
   .\.venv\Scripts\python.exe artifacts/generated-composer-fairbanks-20261201-01/trace_room104.py
   .\.venv\Scripts\python.exe artifacts/generated-composer-heat-cap-ablation-20261201-01/run_ablation.py
   .\.venv\Scripts\python.exe artifacts/generated-composer-heat-cap-ablation-20261201-01/compare_room104.py
   ```

   Chạy từ checkout sạch khi muốn tái lập thêm một lượt. Các script bảo vệ
   kết quả theo thư mục và chỉ dùng DEV-SMALL hoặc hai ca generated-dev
   trong gói. Hai ca gồm đúng config, floor plan và zone map theo receipt
   generator. Thời tiết lấy từ repo. Việc kiểm replay notebook lại trên
   B03 cần corpus nội bộ. Có thể rà số và hash receipt replay mà không có corpus.

   Loss và regret có thể đối chiếu với `evidence/`. Hash summary/decision
   của lần chạy mới có thể khác vì chứa thời gian đo. Gửi nhóm ZIP này,
   kèm câu hỏi cụ thể cho A/C ở bảng trên.

Đã thử nhập bundle vào clone sạch của main và áp dụng phần overlay mã/tài
liệu. 45 test và 20 subtest đạt khi chưa có generated data. Sau đó chép
input Fairbanks trong gói và chạy notebook ComposerV3 đủ 288 bước qua
adapter local. CPU evaluator 128,703 giây. Lượt này kiểm đường dẫn,
runtime và đóng gói. Các benchmark full trong `evidence/` là log đã
ghim từ lượt trước. Clone dùng lại môi trường Python hiện có; chưa
kiểm cài dependency từ đầu hay server Kaggle trong lượt bàn giao.
