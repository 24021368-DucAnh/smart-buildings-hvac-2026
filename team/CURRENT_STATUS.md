> **Cập nhật runtime mới nhất 12/12:** Prototype M44/source e8ded7f đã dừng sau cặp Fairbanks do action/RNG drift; không nộp. M45 tính lại issued first-stage bằng NumPy gốc và giữ reference SciPy gốc; 79 focused tests pass, replay 2016 bước 0 action/RNG mismatch, controller CPU khoảng2x nhanh hơn. Full năm ca của M45 chưa chạy ở commit này. R04 giữ baseline; các trạng thái “full e8ded7f đang chạy” bên dưới là lịch sử prototype. Xem R23_RUNTIME_GUIDE.md và hai receipt M44/M45 trong team/report.

# Cập nhật 12/12/2026 — R23 runtime đang kiểm chứng

R04 vẫn là baseline. R20/M36 có điểm Kaggle đã xem trực tiếp 0.00949;
R23/M43 bị Notebook Timeout, không có điểm. Public gateway 848.1s không
chứng minh hidden evaluation hoàn tất. Các trạng thái cũ bên dưới là lịch sử.

Nhánh `codex/r23-runtime` thêm subclass runtime tùy chọn, không sửa R04 hoặc
R23 gốc: Numba Gaussian moments và rollout explicit-mode, cùng search budget,
RNG, guard và objective. 73 focused tests qua checkout mới, independent review
không có lỗi Critical/Important. Full 5 cặp R04/R23Fast đang chạy trên source
`e8ded7fa0e76f05191620942d9d67c650e28e3fa`, có original R23 shadow kiểm action.
Chưa tuyên bố full pass, gain mới hoặc hidden runtime pass.

Đọc [hướng dẫn và phạm vi](R23_RUNTIME_GUIDE.md). Notebook M44/CPU package
chỉ được đánh dấu theo bằng chứng thực nhận; không auto-submit hoặc merge main.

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
