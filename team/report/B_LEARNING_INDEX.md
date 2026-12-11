# Lộ trình học toàn bộ phần B

## Đọc trạng thái và objective hiện tại

[CURRENT_STATUS](../CURRENT_STATUS.md) là điểm vào gọn. [Cost proxy, reward và fuel budget](OBJECTIVE_ALIGNMENT_20261211.md) có công thức, dữ liệu thật, code/tests và giới hạn;30tests PASS, không benchmark mới. Cùng Notion18.12 lưu full code và handoff.

## Đọc full R08 khi kết quả về

[Playbook A/B/C và code reporter/windows](C_R08_RESULTS_PLAYBOOK.md). Raised-step/target-increase contracts khác R07; exact gates/raw hashes và occupied-window accounting giữ nguyên. New runtime NOT RUN; M18 không đổi.

## R08: code và đối chứng tiếp theo

[Cơ chế/A-B-C](R08_METHOD_AND_ABLATION.md) · [Unit/smoke/Kaggle/M18](../R08_KAGGLE_GUIDE.md) · [Delivery receipt](../research/nmindui_20261209/R08_DELIVERY_20261211.json). Chưa runtime/gain, R04 baseline. R07 full negative đã lưu để giải thích lý do đổi hướng.

## R07 full đã có: hiểu vì sao bị loại

[Report từng ca](../research/nmindui_20261209/R07_RESULTS.md) · [Portable audit/figures/windows](../research/nmindui_20261209/r07_verified_20261211/README.md). VERIFIED10arms, KEEP_R04, mean loss tăng0.0458462%. Đọc cost/electricity tradeoff và phạm vi pump attribution trước khi chọn hướng tiếp. Offline tools chạy export thật, unit mới vẫn NOT RUN. Các nhãn đang chạy bên dưới giữ lịch sử.

## R07 đang full: A/B/C, code và hạn23:59

[Lộ trình](../ROADMAP_00938_20261211.md) · [A invariants](A_R07_INVARIANTS_AND_FAILURES.md) · [B phương pháp đọc reward/windows và code](B_R07_ACCOUNTING_METHOD.md) · [C unit/audit/release commands](C_R07_RELEASE_PLAYBOOK.md). Công cụ mới runtime NOT RUN; source, ZIP và notebooks đóng băng. Full USER_REPORTED_RUNNING, chưa có gain R07. Các nhãn NOT RUN cũ bên dưới giữ lịch sử.

## R07 implementation và SciSpace

Chương18 Notion có phương pháp, hướng dẫn, sáu module và hai file test đầy đủ. [Cách chạy R07](../R07_KAGGLE_GUIDE.md) · [Cơ sở/giới hạn nghiên cứu](R07_RESEARCH_AND_METHOD.md) · [Delivery receipt](../research/nmindui_20261209/R07_DELIVERY_20261211.json). Unit/smoke/full/Kaggle vẫn NOT RUN; R04 baseline không đổi. Source snapshot5188e8f có candidate/code; các commit delivery/docs sau không đổi numerical source.

## Kết quả R06 đã về

[Chốt R06 VERIFIED/KEEP_R04](../research/nmindui_20261209/R06_RESULTS.md): R06 không chấp nhận lần đổi phương án nào; metrics cả 5 ca bằng R04. Chương 17 Notion lưu kết quả, phân tích và provenance. Các ghi chú pending ở chương trước được giữ như lịch sử. Witness verifier vẫn NOT RUN.

## Nghiên cứu hướng phát triển

Chương16 Notion bổ sung [prior art,đóng góp và hướng AHU–plant](R06_DEVELOPMENT_DIRECTION_REVIEW.md);trang16.1 có script/JSON/sourcehash. Literature extraction không là fullPDFreview;plant-onlyexample không là reachablecounterexample. Không có codecontroller hoặc rollout mới.

## Bổ sung M15 — trong lúc chờ R06

Chương15 tại cùng hồ sơ Notion: walkthrough A, reporter R06 và checklist C. Hai trang con chứa source/test nguyên văn của công cụ mới; không thay phụ lục snapshot cũ. [A](A_R06_GUARD_WALKTHROUGH.md) · [B/C](C_R06_RESULTS_PLAYBOOK.md). Unit mới NOT RUN;32passed/1skipped trước đó chưa bao phủ reporter. Controller/payload không đổi.

## Bổ sung R06 — 10/12/2026

Chương14 tại cùng hồ sơ private: phân tích R05, bốn nguồn SciSpace, công thức/source/test của component guard và đóng góp B. Đây là source candidate mới ngoài snapshot106df1c của phụ lục cũ, unit/Kaggle NOT RUN. Xem [nghiên cứu R06](../research/nmindui_20261209/R06_RESEARCH.md). Cấu trúc13chương phía dưới mô tả mốc M13 trước bổ sung.

## Cấu trúc tại mốc M13

Hồ sơ Notion đã mở rộng thành **13 chương**, một phụ lục source đầy đủ của
**19 module chính** và một phụ lục **20 file test**. Root có 13 chương và hai
trang phụ lục; code/test được chuyển trong cùng cây private draft, không đổi
quyền chia sẻ. Không đưa URL/page ID riêng lên public Git.

1. Bài toán HVAC, kiến thức vật lý/control/ML và bản đồ repo.
2. B01/B02: units, policy-visible data, normalization, benchmark/provenance.
3. B03: transitions/schema, collector, building-disjoint split, quality/reuse.
4. B04: persistence/Ridge, 16 features, train-only scaler, đạo hàm và metrics.
5. Diagnostic: residual slices, action coverage, floor/readback, sensor phase.
6. Base benchmark, vai B trong R04/R05, gates và audit.
7. Attribution, timeline, lộ trình đọc và câu hỏi bảo vệ.
8. Theo một transition qua code thật; ví dụ Ridge tính tay và đường audit.
9. Đọc tests: fixture/mutation/assertion, reference độc lập và giới hạn.
10. Toàn bộ 32 benchmark/diagnostic records, 7 dataset records và 1 forecast
    record trong registry có sẵn; không gọi là 40 rollouts độc lập.
11. Hỏi đáp có giải thích và từ điển thuật ngữ dự án.
12. Sáu sơ đồ kiến trúc/luồng dữ liệu/chọn plan/kiểm chứng.
13. Kết quả R04/R05 đã audit: VERIFIED, KEEP_R04; loss tăng0.0054196016%.

## Kiểm chứng và phạm vi

Đã fetch lại **53 trang**: root, 11 chương, hai phụ lục và 39 trang source/test.
19 source modules và 20 test files khớp nguyên văn; mỗi chương có đóng góp.
Kiểm hierarchy: root 13 child pages, phụ lục A 19, phụ lục B 20. Đối chiếu
39 file với Git snapshot 106df1c và source local: không đổi executable.

AST tìm 138 định nghĩa hàm test trong 20 file. Đây không phải 138 tests vừa
chạy/passed. Lượt unit user gần nhất 73/1/47 có phạm vi tám file riêng.
Không chạy lại tests/model/simulator/install/benchmark/Ollama/Kaggle trong
lần soạn này. Ví dụ tính tay là minh họa, không kết quả dataset hoặc control.

Mỗi phần ghi đóng góp thuộc vai B và điều cần hiểu/kiểm. Không tự xác nhận cá
nhân viết mọi dòng, không nhận thay A/C/nmindui; code/docs có AI hỗ trợ. Hồ sơ
chỉ phủ nguồn repo đã đọc, chưa đọc lại toàn bộ PDF FINAL v2.1 hoặc nghiên cứu
ngoài repo. Raw corpus/model/log lớn không được replay. R05 đã audit KEEP_R04; B05 OFF. Các số 53 trang/11 chương bên trên là mốc M12; M13 thêm hai trang và cập nhật kết quả.

Context7 đã đối chiếu Ridge/train-only preprocessing; yêu cầu 1.6.1 nhưng
phục vụ 1.7.1 gần nhất. Implementation Ridge thực tế là NumPy trong forecast.py.

## Bản local và cách đọc bằng Git

Private navigation/read-back: artifacts/b-notion-learning-20261210/
notion-expanded-pages.json. Source pins: notion-expanded-sources.json. Bản dự
phòng 11 chương: cùng thư mục, expanded/chapter-01.md đến chapter-11.md.
Các file local này ignored và không được công khai trên Git.

Đọc bằng repo: [dictionary](../data_dictionary.md), [B03](../B03_PLAN.md),
[B04](../B04_PLAN.md), [diagnostic](../B04_DIAGNOSTICS.md),
[phương pháp](B_EXPERIMENT_METHOD.md), [disclosure](../B_DELIVERY_CHECKS.json).


## Cập nhật kết quả và sơ đồ M13

[Sơ đồ kiến trúc](E_SYSTEM_ARCHITECTURE.md) và
[kết quả R05](../research/nmindui_20261209/R05_RESULTS.md) đã có.
Offline audit/export được chạy từ raw ZIP, không benchmark mới. Summary dùng
check ngoài/trong được copy từ ZIP; xem received_provenance để hiểu giới hạn.
Các công việc sau cập nhật cùng Notion root, source/diagrams/evidence khi bị
ảnh hưởng; không tự thay chia sẻ. M12 coverage JSON giữ lịch sử, không ghi đè.
