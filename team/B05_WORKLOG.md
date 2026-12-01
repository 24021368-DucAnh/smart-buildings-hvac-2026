# B05 — Nhật ký đóng góp, thời gian và bằng chứng

## Kết luận kỹ thuật B05/B06 — 29/11/2026

Theo quyết định Member B cho đợt bàn giao này, giữ **B05 OFF**. Trên đủ năm
ca DEV-SMALL × 8.640 bước, loss trung bình PID-water / FIXED / RULE là
0,08769696 / 0,08839287 / 0,08789856. FIXED và RULE đều trượt ngưỡng chọn.
Ridge 30 phút trượt vòng offline và thử xung sưởi trượt ở Fairbanks. Giữ
bằng chứng nhận diện điều kiện sưởi, làm mát và fallback trong [B05_PLAN.md](B05_PLAN.md).

Giữ **B06 OFF**. Pilot Gemini về hiệu chỉnh online là bằng chứng sàng lọc
456 bước trong sandbox. Chưa có bộ hiệu chỉnh online trong bản chính hoặc
đối chứng full trên máy gốc. Worst Zone dùng ngưỡng cố định và được ghi
riêng ở B07. V2 vẫn là bản chính, holdout đóng, chưa submit ComposerV3.
Đây là kết luận kỹ thuật của Member B. Xác nhận G2 của nhóm còn chờ.

Phiên 27/11/2026 tiếp tục trên nhánh `codex/b-stage1-audit-20261126`.
Nền Git lúc chạy `32095b9f9b00fe632e2e0c653a7609fac512e9b1`,
đối chứng PID-water `6fb101e6932ba4c106c8d0d289ac8fe55a29abef`.
Kết quả từng ca, phương pháp và giới hạn ở [B05_PLAN.md](B05_PLAN.md).
Dữ liệu, log thô và bản sao nguồn thí nghiệm lưu nội bộ dưới `artifacts/`.

## Công việc và người phụ trách

| Hạng mục | Member B | Codex / nguồn kế thừa |
| --- | --- | --- |
| Nền và đối chứng | Chọn nhiệm vụ, yêu cầu khóa PID-water để so, định phạm vi discrete và holdout | Codex đối chiếu SHA/config, tổ chức chạy và ghép log. PID-water, evaluator, simulator và công thức reward kế thừa từ starter kit Apache-2.0. |
| Làm mát | Yêu cầu thử bật sớm, đối chiếu Phoenix và truy nguồn chênh qua AHU/VAV, đo đủ năm ca | Codex viết/sửa overlay nghiên cứu, verifier, chạy local và phân rã reward. Bản review AI đọc bằng chứng và phát hiện cần áp giới hạn regret theo từng ca. |
| Dự báo và sưởi | Chỉ đạo hoàn thiện B05, giới hạn lệnh và yêu cầu tiêu chí định trước | Codex triển khai thử Ridge đúng horizon, probe và pilot xung sưởi, đo và lập hồ sơ. Dùng các hàm Ridge hiện có trong repo. |

Member B là owner và đặt yêu cầu. Các mục trên ghi nhiệm vụ quan sát được
và công việc đã thực hiện với AI. Việc Member B tự đọc, kiểm lại, viết và
trình bày báo cáo có nhật ký riêng khi thực hiện, với bằng chứng tương ứng.
Review AI là đánh giá kỹ thuật. G1/G2 của nhóm đang chờ.

## Thời gian đo được

Mốc giờ UTC+7. Với hàng ghi `file`, giờ là lúc tệp bằng chứng được ghi,
không phải giờ bắt đầu hay giờ làm của người. Wall là thời lượng thực
từ đầu đến cuối lượt đo. CPU là tổng thời gian hệ thống và người dùng
của tiến trình đo. Chạy song song nên không cộng wall từng ca thành thời
gian của phiên. [Tài liệu Python 3.12](https://docs.python.org/3.12/library/time.html#time.process_time).

| Công việc | Mốc kết quả UTC+7 | Wall (giây) | CPU (giây) | Receipt nội bộ |
| --- | --- | ---: | ---: | --- |
| Forecast 30 phút, offline | 27/11 00:31:29 (file) | 0,74 | Chưa đo | `b05-horizon30-20261127-01/result.json` |
| RULE full Fairbanks | 27/11 00:34:24 (receipt) | 404,12 | 395,97 | `b05-fairbanks-rule-full-02/run.json` |
| RULE full Denver | 27/11 00:39:17 (receipt) | 697,40 | 682,97 | `b05-denver-rule-full-02/run.json` |
| RULE full Atlanta | 27/11 00:36:44 (receipt) | 544,07 | 532,56 | `b05-atlanta-rule-full-02/run.json` |
| Sưởi có sẵn áp, phép đo t+1 | 27/11 00:37:48 (file) | 83,71 | 82,17 | `b05-heating-existing-pressure-20261127-01/result.json` |
| Sưởi có sẵn áp, phép đo t+2 | 27/11 00:40:15 (file) | 79,26 | 76,91 | `b05-heating-existing-pressure-20261127-02/result.json` |
| Pilot xung sưởi Fairbanks | 27/11 00:43:19 (file) | 68,64 | 65,81 | `b05-fairbanks-heat-pulse-pilot-01/result.json` |
| Pilot xung sưởi Denver | 27/11 00:44:09 (file) | 118,39 | 113,98 | `b05-denver-heat-pulse-pilot-01/result.json` |
| Phân rã pilot từ log có sẵn | 27/11 00:45:45 (file) | 0,78 | 0,69 | `b05-heat-pulse-pilot-20261127-01/paired-pilot-diagnosis.json` |

Điều phối riêng ba RULE full mất 698,85 giây wall.
Full pytest ghi nhận 250 test và 34 subtest đạt, 15 cảnh báo thư viện,
wall 107,54 giây. Lượt này chưa đo CPU của pytest.

Các lần dừng 26/11 có sidecar `interruption.json`. Hai lần gọi pilot 1.440
qua CLI benchmark bị từ chối trước mô phỏng vì CLI nhận 288/8.640. Pilot
thực dùng evaluator trực tiếp với pin theo cùng phương pháp như đoạn thử A.

## Mốc tra để viết báo cáo

| Bằng chứng | Tệp dưới artifacts | SHA256 |
| --- | --- | --- |
| Đối chiếu đầy đủ, ngưỡng gốc từng ca | `b05-devsmall-suite-20261126-01/paired-devsmall-result-guard-v2.json` | `73fbf1bdc7a537634f1f4a4b5b10dfbe01474ef69a83c7f4e7f3be5a39183d0a` |
| Phân rã loss theo pha, đủ năm ca | `b05-devsmall-suite-20261126-01/complete-rule-20261127-01/phase-decomposition.json` | `91686605445d032fb244a6def815051038ed3cf1376287f29a88e5664cab8140` |
| Dự báo 30 phút và split theo tòa | `b05-horizon30-20261127-01/result.json` | `08bd4fc3dce6b8060abb6e348a4bb3b0fbdfffb52f358afd99931cf770f043b0` |
| Sưởi với áp dương, đo t+2 | `b05-heating-existing-pressure-20261127-02/result.json` | `f08c2830792c544cdd118c64ffae6f75b10848ee9a99aa91c44a4daeaaade7e9` |
| Pilot hai ca train | `b05-heat-pulse-pilot-20261127-01/paired-pilot-result.json` | `668a86ff8f04d84feb76b5d470da8da863ede4e2dfaa1d7e92c3e803f3be54ad` |
| Phân rã pilot theo ngày và pha | `b05-heat-pulse-pilot-20261127-01/paired-pilot-diagnosis.json` | `03eff97e016833b4ffa8f22086dbdc5823a69fa215577d2a0dff6044daf3e706` |

[Notebook nghiên cứu](../notebooks/B_research.ipynb) bổ sung phần tự tính B05. Đã chạy lần lượt 11 ô Python trên bản xuất nguồn sạch, không có corpus hoặc artifact nội bộ. Wall 0,20 giây và CPU 0,11 giây, dùng môi trường Python đã cài. Receipt ở `artifacts/b05-notebook-verification-20261127-01/verification.json`.

### Đo bổ sung từ log

| Công việc | Wall (giây) | CPU (giây) | Receipt | SHA256 |
| --- | ---: | ---: | --- | --- |
| b05-latency-fallback-20261127-01 | 27,33 | 26,86 | `artifacts/b05-latency-fallback-20261127-01/result.json` | `1052b145514fb2eddf0811f3d826a58152e97bfe0f3ea9834aaaf380438e7662` |
| b05-room-regret-devsmall-20261127-01 | 82,65 | 80,09 | `artifacts/b05-room-regret-devsmall-20261127-01/result.json` | `10f9d236cb46c55c90d4163864bf0125bd59f55ea3a8d0673599b8bdab2db085` |

Codex hỗ trợ phép đo và đối chiếu. Hai phép đo dùng lại nguồn lịch sử và
không có điểm mới, giờ công cá nhân hoặc truy cập holdout.

## Nhật ký giờ công Member B

Giờ công đã xác nhận **chưa có dữ liệu**. Quy tắc của giảng viên về cách
tính yêu cầu 40 giờ/tuần vẫn chưa xác minh từ thông báo gốc trong hồ sơ
hiện có. Không quy đổi wall/CPU, số commit hoặc giờ của Codex thành giờ công.

| Ngày, giờ bắt đầu–kết thúc và múi giờ | Việc Member B trực tiếp thực hiện | Phút thực làm | Tệp, commit hoặc ghi chú đối chiếu |
| --- | --- | ---: | --- |
| — | Chưa có mục được Member B ghi nhận | — | — |
