# Trạng thái hiện tại — đọc trang này trước

**12/12 — R23 timeout đã xác minh:** SubmissionDetails version381420745 ghi vượtallowedruntime, no score. Publicgateway chỉ1caAtlanta thành công848.1s. R20version381305035Succeeded/public0.00949 đã đọc live; R04baseline. [Hồ sơ họcB mới và giới hạn](report/B_LEARNING_UPDATE_20261212.md), [receipt timeout](report/R23_TIMEOUT_20261212.json). NotionB thêm chương19/5trang/609dòngsource; những mục chờR23 bên dưới là lịch sử. Không đổi controller hoặc chạy lạibenchmark.

**12/12 — R20 diagnosis và hướng kế tiếp:** [phân tích](report/R20_DIAGNOSIS_AND_NEXT_20261212.md). Fairbanks cost+carbon saving3.70006e-5 bù comfortincrease5.62776e-6, nên totalloss giảm nhưng strictcomfortgate fail. Không có rawR20trace để kết luận giờ/zone/mép gây vi phạm. Không lặp passive-reserve đã thất bại. Ưu tiên nghiên cứu deadline-aware startupMPC trênR04, sau diagnostic opportunity; chưa implementation/run. R23 giữ frozen, chưa có score mới trong lượt này; R04 baseline.

## Cập nhật12/12 — điểm và nghiên cứu mới

**R20 EarnedMargin M36 đạt0.00949 theo ảnh submissions người dùng gửi.**
R18/M34, R13/M25, R15/M29 và PressureTrim hiển thị0.00952. R23/M43 còn
Notebook Running trong ảnh, chưa có điểm; không phải live job poll ở đây.
R04 là baseline đối chứng, R20 là best reported submission; goal0.00938 chưa đạt.

[Thành quả, thuật toán, đóng góp A/B/C và các kết quả âm](report/TEAM_PROGRESS_20261212.md)
· [Ledger nguồn/hash và15remote tips](report/TEAM_PROGRESS_20261212.json).
R20 DEV giảm0.270469% trên5ca nhưng fail strict comfort Fairbanks; R23 mới
có2full-length pairs, chưa full-roster. R18 đã chạy pilot inactive, không còn
NOT RUN. Tách điểm từ ảnh và portable Git evidence khỏi rawaudit/liveverification.
Không đổi controller hoặc merge main trong đợt đồng bộ này.

Các trạng thái “chưa có leaderboard gain”, “R18 chưa chạy”, “M29 đang chờ”
ở bên dưới được giữ như lịch sử và được phần12/12 này thay thế.


Cập nhật11/12/2026. **Mục tiêu Kaggle 0.00938 chưa đạt; R04 vẫn là baseline.** Full R08 đã về và audit VERIFIED / KEEP_R04. R11 có pilot dương nhỏ nhưng dưới ngưỡng tiến triển, không mở full hoặc promote.

## Bàn giao hiện tại: R18 chưa chạy, nghiên cứu đã ghi lại

Người dùng yêu cầu đóng gói và push ngay. [HANDOFF R18](HANDOFF_R18_20261211.md)
liệt kê source A/B/C, lệnh kiểm/pilot/audit và mọi phần NOT RUN.
[Nghiên cứu notebook, discussion và SciSpace](report/EXTERNAL_RESEARCH_20261211.md)
đã đối chiếu các hướng trùng/thất bại. Nmindui public V2 khớp controller đang kế thừa;
không tìm thấy public controller mới hơn. Lỗi phantom occupants đã được upstream
sửa trong source nhóm; chưa có cơ sở quy khoảng cách DEV/LB cho lỗi này.

R18 source/tools hoàn tất và focused suite **92passed,44subtests,76.59s**;
static review độc lập đã đóng các issues. **Pilot/full/gateway/score R18 NOT RUN**.
Không mở benchmark mới lúc bàn giao. R04 vẫn baseline, goal0.00938 chưa đạt.
M34 được xuất với nhãn thử nghiệm; delivery receipt ghi exact source/hash.
Các mục bên dưới bảo lưu phân tích và thứ tự ưu tiên trước khi M29 có điểm.

## M29 đã có điểm do người dùng cung cấp

Người dùng cung cấp R15/M29 version381130148 (dxngcm/team3-r15-recoveredpulse-m29), displayed score0.00952. Chưa đối chiếu remote executable source; không có gain hiển thị so với R04. Giữ nguyên notebook. R08 user ZIP/summary vừa gửi khớp exact bản audit cũ, KEEP_R04. Không chạy lại benchmark.

[Phân rã R13/R14/R15 mới](report/R15_ABLATION_DIAGNOSIS_20261211.md): Atlanta không chọn pulse, reported candidate CSV giống R13; Phoenix38pulse regressed, Denver75pulse cải thiện comfort nhưng weightedcost/carbon tăng. Chỉ xóa hai regression giữ nguyên mọi ca khác sẽ tăng DEVgain0.4100→0.4158%, chưa là đòn bẩy chính cho goal. Tool/nguồn/arithmetic được kiểm,18tests pass; chưa independentrawfullaudit hoặc score mới. Không tạo notebook mới vì prediction không đổi.

## Ưu tiên thử competition sau khi fetch Git

Đã phát hiện nhánh đồng đội `codex/r15-recovered-pulse`, remote tip b791f870548798f07abed6174e7460bbc6446d1d: báo cáo full R15 giảmmean0.409985957%, nhưng Phoenix/Atlanta fail per-case gate. Agent tại đây đã kiểm source/embedded/notebook hashes và59tests ở checkout sạch; chưa audit raw10arms hoặc gateway/score. **Ưu tiên thử M29 nguyên byte nếu muốn đo leaderboard; giữ R04 bản chính.** [Chi tiết và giới hạn](report/R08_FULL_R11_PILOT_20261211.md). M21 posttrim là checkpoint phụ; tên R11 ở hai nhánh khác thuật toán, luôn dùng policy/hash để phân biệt. Không merge tự động.

## Kết quả và bước tiếp theo

[Đọc kết quả R08 full / R11 pilot, giải thích A/B/C và quyết định](report/R08_FULL_R11_PILOT_20261211.md).

| Thành phần | Kết quả thật | Quyết định |
|---|---|---|
| R04 | Baseline đã có bằng chứng; [fallback M04](submission/Team3_R04_M04_20261210.ipynb) | Giữ làm bản chính |
| R08 full | Đủ5ca/10arms/8640 bước, loss tăng0.00588764%; chỉ Fairbanks raised112 | KEEP_R04; M18 giữ nguyên byte, không promote |
| R09/R10 pilot | Loss tăng0.75482% /0.79763% trên Fairbanks2016 | Dừng, M19/M20 lưu nghiên cứu |
| R11 pilot | Fairbanks2016, loss giảm0.05181660%, accepted747/769, errors0 | Dưới gate0.1%; chưa full/score, M21 thử nghiệm |
| Goal0.00938 | Chưa có submission đạt hoặc DEV gain đủ cơ sở dự báo | Không cam kết đạt hôm nay |

Không cần chạy lại R08. M21 là notebook competition thử nghiệm; notebook CPU R04/R11 là công cụ nghiên cứu riêng. [Guide R11](R11_KAGGLE_GUIDE.md) chứa lệnh kiểm và artifact; không bắt team chạy full cho candidate chưa qua pilot gate.

## A/B/C đã làm độc lập

- A: R11 tính lại flow/coil một hàng tại pressure sau trim; per-zone/component guards và flag-off/reset. Không đổi R04/R08.
- B: raw audit R08, window accounting; R11 pilot hai arms, audit đủ132source/5original/5staged và SHA độc lập; regression tests chống thiếu inventory/receipt sai.
- C: M21/source-aware CPU builder/auditor và guide; phân biệt experiment/rejected/release; ghi log và Notion cùng dossier.

Giữ original full gates gain>=0.1%, mỗi ca delta loss<=1e-7, comfort<=1e-6, activation/provenance/contract. R11 chưa qua pilot progression nên không hạ gate để mở full. Đích user trước23:59; freeze23:00 là đề xuất. Nhánh dài hạn: dự báo nhu cầu nhiệt theo horizon và storage/recovery, cần kiểm chứng mới, chưa triển khai MPC.

Các mục frozen/source bên dưới lưu lịch sử; trạng thái hiện tại nằm ở bảng trên.

## Nguồn và notebook đang đóng băng

- CPU nghiên cứu: `kaggle-r08-cpu.ipynb` + `r08-source.zip.bin`, source snapshot `cd6a58192063ea37c51413bad3d5133d1ca5859d`; source ZIP SHA256 `1c3ccfd635e7ed7d1cd4886910bba9f99ac54acda765b7ee49ad6dbbe969ab06`.
- Competition candidate: [M18](submission/Team3_R08_M18_20261211.ipynb), control SHA256 `bd7457a62b6112c8b1b0bb898fdc2bc8351bae013603b10db6d91ccf012c602a`. Chưa có gateway/score, không coi là bản tốt hơn R04.
- [Delivery receipt](research/nmindui_20261209/R08_DELIVERY_20261211.json), [unit/smoke evidence](research/nmindui_20261209/R08_USER_VALIDATION_20261211.json). Không rebuild gói để audit một lượt đã chạy.

## A/B/C tiếp tục thế nào?

**Nghiên cứu độc lập mới đã chạy:** [plant microbenchmark](report/INDEPENDENT_PLANT_RESEARCH_20261211.md),16 ca nhân tạo trong 0,579 giây,49 tests pass. Greedy water target chỉ tốt hơn 0.07264% năng lượng quy đổi ở tải cao liên tục, kém ở hai tải thay đổi; không là reward/score hoặc cơ sở promote. Mọi ca cấp đủ heat và cùng terminal 350 K. Controller/CPU/M18 vẫn giữ nguyên. Hướng tiếp để nghiên cứu là tính gas+pump+storage theo thời gian, không sửa ngưỡng mù.

| Vai | Đã có trong lúc chờ | Khi full về |
|---|---|---|
| A: zone/air | Invariants, target-vs-currentwater, giới hạn capacity/storage và fuel budget | Đọc comfort/occupied windows, kiểm nguyên nhân regression; không suy guarantee từ công thức |
| B: evaluation/pump | Source-bound auditor/reporter/windows; diagnostic đối chiếu proxy với reward thật | Audit đủ10arms/5ca/8640, phân rã gain/components/meters/activation |
| C: plant/release | M18 lịch sử, M21 thử nghiệm, fallback R04 | Đúng source/version/gates/gateway trước người dùng nộp; ghi score thật |

Lịch sử trước khi full R08 về: nhóm giữ original gates và đề xuất freeze23:00. Trạng thái mới R08/R11 và quyết định không mở full R11 ở đầu trang thay thế kế hoạch chờ cũ.

User cho phép agent tự chạy necessarylocaltests/experiments và futureKaggle uploads; tránh duplicate lượt đang chạy. Competition submit/release cần chỉ dẫn riêng. Ghi chi tiết trong [development log](DEVELOPMENT_LOG.md); các nhãn cũ trong guide/Notion giữ lịch sử, trang này là trạng thái hiện tại. Cập nhật gọn, không gửi lại nhiều khối lệnh khi chưa có việc mới.
