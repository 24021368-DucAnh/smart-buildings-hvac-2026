# Kế hoạch chung R01/R04 — đọc trước khi làm

Cập nhật10/12/2026, giờ Việt Nam/Thái Lan (UTC+7). Đây là hướng đã chốt;
benchmark dùng để kiểm chứng hiệu quả, không phải để chọn lại kế hoạch.

## Trạng thái chốt sau audit

R04 DEV-SMALL đã **VERIFIED**, đủ10arm, gateđạt, mean giảm0.1213676536%.
[Bằng chứng đầy đủ](research/nmindui_20261209/R04_VERIFIED_RESULTS.json).
Các phần PENDING bên dưới là lịch sử trước audit; không phải yêu cầu chạy lại.
Codex không chạy thêm benchmark. A/B/C chuyển sang thử nghiệm R05 riêng với
R04 làm baseline; không sửa R04 đã xác minh hoặc tự đổi notebook default.

## 1. Đích đến và phần đóng góp

Giữ R01 kế thừa nmindui làm baseline. R04 chỉ giảm áp suất AHU và tăng damper
của **mọi zone** tương ứng để giữ lưu lượng. Không chuyển sang toàn bộ HeatTrim
H0–H3 hoặc bật nguyên gói5flags trước hạn báo cáo. Xem
[so sánh các đề xuất](research/nmindui_20261209/PLAN_SELECTION_20261210.md) và
[thiết kế, phương trình, gate](../docs/superpowers/specs/2026-12-10-nmindui-pressure-trim-design.md).

Đóng góp nhóm cần bảo vệ: ràng buộc bảo toàn flow mọi zone, triển khai độc lập có
bật/tắt, kiểm tra action sau encoding và đối chứng có provenance. Ý tưởng siết
pressure đến từ teammate; observer/online identification/dispatch gốc của
nmindui là kế thừa Apache-2.0. Không gọi static-pressure reset là phát minh mới
hoặc R04 là mô hình ML mới. Code/tests/đóng gói có AI hỗ trợ; giờ công con người
và mức tự viết của từng thành viên chưa được cung cấp, không tự gán.

## 2. Trạng thái thật hiện tại

| Phần | Trạng thái | Ý nghĩa |
|---|---|---|
| R04 policy và kiểm tra vật lý/action | VERIFIED | Có code và review; chưa tự chứng minh gain |
| Source sạch trước đóng gói | VERIFIED |293tests+34subtests,14cảnh báo dependency cũ |
| Activation local288bước | VERIFIED,6/6arm | Fairbanks9/52,Denver29/162,Phoenix0/36 lượt ON có trim; guard0; không suite mean |
| Full local5cặp | INTERRUPTED_BY_USER | User yêu cầu dừng; mới1/10arm, không có mean, không tái chạy local |
| Kaggle v1 | FAILED_SETUP | Python3.12 thiếu ensurepip; chưa tới simulator |
| Kaggle v2 | VERIFIED_FULL trong notebook đã đọc; receipt audit PENDING | Run r04-3a8eeaa4eb06 hoàn tất; summary/ZIP chưa được kiểm độc lập |
| Gain DEV-SMALL | Theo log user, chờ artifact audit | Mean R01≈0.01133136,R04≈0.01131761,giảm≈0.121%; runner ELIGIBLE_FOR_REVIEW |
| Release/Kaggle leaderboard | NOT VERIFIED | Chưa đổi default hoặc submit |

**Mình (Codex) đang làm:** chốt tài liệu, phân công và công bố nhánh để nhóm cùng
đọc; đã triển khai R04, runner, notebook và sửa setup thiếu ensurepip. Không còn
chạy benchmark local, không tự chạy Kaggle, không mở holdout hay submit.
**Bước tiếp theo thuộc nhóm:** B tải summary và ZIP của run đã hoàn tất r04-3a8eeaa4eb06; không cần chạy lại
chỉ vì đang chờ review. Codex chỉ phân tích kết quả/sửa lỗi khi nhóm yêu cầu, notebook cho thấy loss giảm ở5/5ca; phân rã components/provenance và báo cáo cuối
cùng còn PENDING.

## Đợt hoàn thiện A/B/C đang thực hiện

User đã giao Codex tiếp tục phát triển cả ba phần. Không đổi policy hoặc chạy
thêm benchmark/huấn luyện. Các lần chạy Kaggle/local/Ollama mới do user thực hiện
sau khi nhận lệnh và mục tiêu. Các test mới dưới đây **NOT RUN**, không cộng vào
310test đã kiểm trước merge.

| Phần | Sản phẩm mới | Việc người thật cần làm tiếp |
|---|---|---|
| A | [Chứng minh flow và giới hạn](research/nmindui_20261209/A_FLOW_VERIFICATION.md), test AHU cap/reheat | Đọc, giải thích được phép biến đổi; user chạy test đã chuẩn bị rồi A review kết quả |
| B | `team_tools/audit_r04_results.py`, test importer, [hướng dẫn audit](R04_RESULTS_AUDIT_GUIDE.md) | Tải summary/ZIP run có sẵn, không rerun; user chạy kiểm tra offline sau khi nhận lệnh |
| C | [Kết quả sơ bộ](research/nmindui_20261209/R04_RESULTS.md), JSON giá trị hiển thị, biểu đồ có sẵn | Đọc bảng5ca và giới hạn; bổ sung components sau audit raw hợp lệ |

Raw summary/ZIP chưa được user tải về tại thời điểm chuẩn bị. Vì vậy audit và
phê duyệt phát hành còn PENDING. Tài liệu/fixtures mới không tự chứng minh thêm
gain; số hiện có vẫn là output notebook đã gửi, được ghi đúng precision hiển thị.
Code mới phát triển trên nhánh `codex/r04-abc-evidence`; chưa promote default.

## 3. Cấu trúc hiện tại và đường chạy

```text
smart_buildings/                         simulator/reward/scenarios chính thức — giữ nguyên
team/research/nmindui_20261209/
  nmindui_original.py                    controller nmindui được pin nguồn
  policy.py                              R01: wrapper/reset
  pressure_trim.py                       R04: chỉ đổi pressure/damper
  PROVENANCE.json                        nguồn, license, attribution
  PLAN_SELECTION_20261210.md              so sánh phương hướng teammate
team/evaluate_nmindui.py                  đăng ký R01/R04 và xuất diagnostics
team_tools/
  run_batch.py                           chạy từng arm qua evaluator
  assemble_benchmark.py                   kiểm/ghép đủ bộ, scorer gốc
  run_nmindui_pressure.py                 roster, pins, budgets, paired report
  build_kaggle_r04_cpu.py                 đóng gói source/notebook cho Kaggle
configs/benchmark_manifest.yaml          đúng5ca DEV-SMALL
tests/test_nmindui_pressure_trim.py       vật lý, encoding, reset, flag-off
tests/test_nmindui_pressure_runner.py     receipt, deadline, guards, đủ/thiếu bộ
tests/test_kaggle_r04_cpu_package.py      notebook, runtime setup, export lỗi
team/submission/Team3_R01_R04_CPU_RESEARCH.ipynb  notebook nghiên cứu v2
team/KAGGLE_R04_CPU_GUIDE.md              upload/chạy/tải kết quả
artifacts/                               output local, không push Git
```

Luồng: obs/metadata → observer/dispatch R01 → plan AHU → R04 pressure/damper →
encoding và plant R01 giữ nguyên → simulator chính thức → reward/diagnostics →
runner kiểm pins → assembler → bảng từng ca và quyết định. Packaging không đổi
reward, scorer hoặc công thức điều khiển. Notebook nghiên cứu khác notebook
nộp leaderboard; source ZIP phải khớp checksum notebook.

## 4. Việc cụ thể A/B/C — làm chung một thí nghiệm

Không chia2người tuning leaderboard và1người nghiên cứu rời ở giai đoạn này.
Một thí nghiệm chung giúp kiểm chứng đóng góp trước hạn, tránh nhiều nhánh chưa
đủ bằng chứng. Ownership dưới đây là việc cần kiểm/hoàn thiện, không xác nhận
con người đã tự viết phần code AI hỗ trợ.

| Người | File chịu trách nhiệm | Đầu vào → đầu ra | Việc làm và tiêu chí xong |
|---|---|---|---|
| A — vật lý/zone | pressure_trim.py (review), tests/test_nmindui_pressure_trim.py | R01plan+metadata → giải thích và kiểm all-zone invariant | Đọc phương trình Pnew=max(200,P*max(d)^2),dnew=d*sqrt(P/Pnew); kiểm zone inactive, floor/OFF/full-open, actualfloat32, flag-off/reset; ghi một trang giải thích và giới hạn roundoff |
| B — chạy/đo | team/KAGGLE_R04_CPU_GUIDE.md; notebook RESEARCH; run_nmindui_pressure.py và test runner nếu có lỗi thật | Notebookv2+sourceZIP đúnghash → r04-summary.json+r04-results.zip | CPU/InternetON,MODEfull; chạy1batch, giữ mọi lỗi; kiểm10arm,5cặp,8640bước,guard0,pins; báo status và từng ca; không tự tuning hoặc subset mean |
| C — hệ thống/báo cáo | pressure_trim.py (nếu cần sửa); R04_RESULTS.md/json sẽ tạo sau kết quả; README/PROJECT_KNOWLEDGE | ChecklistA+bằng chứngB → bảng/biểu đồ/diễn giải và đề nghị tích hợp | Kiểm chỉ2field pressure/damper đổi, plant giữ; phân rã comfort/cost/carbon; viết attribution và limitations; không sửa notebook nộp R01 trước evidence |

A sửa tests và review, C sửa implementation khi có lỗi được xác nhận; không
đồng thời sửa cùng file. Nếu cần sửa policy phải freeze phiên bản mới và thử
nghiệm lại đúng protocol; không vá source của batch đang chạy. B ghi rõ runID,
sourceSHA, package versions và lỗi. Không ghép R01local với R04Kaggle.

## 5. Thứ tự làm đến ngày mai

1. **Bây giờ:** A/C đọc source và spec; B tải output run r04-3a8eeaa4eb06 đã hoàn tất; không chạy lại vô ích.
   [Hướng dẫn](KAGGLE_R04_CPU_GUIDE.md). Không dùng notebookv1 lỗi ensurepip.
2. **10/12 hoặc trước14:00 ngày11/12:** B thu kết quả full đã chạy,
   tải summary+ZIP; nếu lỗi, giữ output và gửi traceback, không sửa gate.
   Mỗi arm tối đa1800s; batch14400s;1worker/thread;0retry tự động.
3. **11/12,14:00–18:00:** A/C/B kiểm chéo, lập5row R01/R04/delta/comfort/cost/carbon,
   giải thích ca tốt/xấu; Codex có thể hỗ trợ đọc summary khi được gửi.
4. **Khóa kỹ thuật đề xuất20:00 ngày11/12:** dừng thêm cơ chế, ưu tiên report.
   Hạn báo cáo user cung cấp:23:30 thứHai14/12. Các mốc trung gian là kế hoạch,
   không phải xác nhận đã hoàn tất hoặc cam kết máy chạy đúng thời gian.

## 6. Checklist ra quyết định, không đổi theo outcome

- [ ] Đúng5scenario trong manifest ×2policy ×8640bước, đủ10arm finite, provenance hợp lệ.
- [ ] Cùng frozen source/config/packages; không sửa official code hoặc mở holdout.
- [ ] Không fallback/guard; R04 có activation thực.
- [ ] Mean equal-weight loss=mean(abs(return/8640)), chỉ tính khi đủ bộ.
- [ ] Relative mean loss giảm>=0.1%.
- [ ] Mỗi ca total-loss regression<=1e-7; weighted comfort increase<=1e-6.
- [ ] Báo đủ mọi ca, runtime/CPU nếu có, modelFanWh khác năng lượng thực đo.
- [ ] Phân biệt inherited/teammate/group/AI; nhóm hiểu và review trước release.

Đạt numerical gates → **ELIGIBLE_FOR_REVIEW**, chưa tự submit hoặc đổi default.
Trượt performance/guard → **KEEP_R01**. Thiếu/lỗi evidence → **INCONCLUSIVE**,
mean=null. Kết quả âm là kết quả nghiên cứu hợp lệ nhưng không gọi là cải thiện.

## 7. Lấy notebook và source từ Git

Notebook v2 trong `team/submission/Team3_R01_R04_CPU_RESEARCH.ipynb` khớp payload
frozen6cd9e21 đã gửi user. Người đã có Dataset giữ nguyên Dataset đó. Người mới
có thể tái tạo đúng file payload từ lịch sử Git (chạy từ rootrepo):

```powershell
git -c core.autocrlf=false -c core.eol=lf archive --format=zip --output=r04-source.zip.bin 6cd9e21959cf7f833c32b432104d6a9dd71c4fb1
```

SHA256 payload phải là
`7b62f01dcc0bd21a638db351bdc7fcdef49c180793bb19537ab485358205242c`.
Upload file này lên DatasetPrivate rồi gắn notebook. FileZIP không commit vàoGit.
Nếu tạo gói mới bằng builder, dùng notebook và payload **của cùng gói**, không
trộn notebookv2 cũ với sourceZIP tạo từ HEAD mới. Chi tiết trong guide.

## 8. Phần tiếp nối sau báo cáo

Chỉ xét một cơ chế mới mỗi lần, với baseline/gates chốt trước outcome. HeatTrim
H0–H3, coefficient electricity/gas hoặc learned predictor là roadmap nghiên cứu
riêng; chưa được triển khai/đánh giá trong thí nghiệm R04 này. Dự báo MAE tốt hơn
không tự chứng minh control loss tốt hơn. Không dùng leaderboard để thay thế
đối chứng và không mở frozenholdout khi chưa có quyết định nhóm.


Chi tiết trạng thái log mới: [R04_KAGGLE_STATUS](research/nmindui_20261209/R04_KAGGLE_STATUS.md).
