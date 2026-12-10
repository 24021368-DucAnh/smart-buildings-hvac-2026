# C — Nhận kết quả R04/R06, audit và hoàn thiện báo cáo

Ngày10/12/2026. User báo Kaggle đang chạy, chưa có output R06. Giữ payload source c5cdc33, ZIP30bcc20b3f3be9ee2b60df19d5b7fb64927eaa342731f4f5c2a09d4105d11e00. Không đổi notebook đang chạy hoặc tạo benchmark khác để thay kết quả. Tài liệu/công cụ có Codex hỗ trợ; giờ công và chữ ký release của thành viên chưa được suy từ commit.

## 1. Công việc C làm được ngay
Đọc manifest nguồn, phân biệt notebook nghiên cứu và notebook competition, chuẩn bị cấu trúc thư mục mới cho kết quả tải về, ghi trial/prefix/mode khi có log và để cột score trống. Không cần dừng/chạy lại Kaggle. Phần plant controller, action encoding và server handshake giữ nguyên.

Notebook CPU R04/R06 cần Internet ON khi setup, chạy10arms×8640steps; nó xuất bằng chứng nghiên cứu. Notebook competition M14/M15 tự chứa controller và dùng dữ liệu cuộc thi,CPU,Internet OFF theo guide; user manual Save&Run/Submit và ghi version/submissionID/score riêng. Một notebook mới có cùng control hash không là thuật toán mới.

Đóng góp C ở bước này là composition/đóng gói có thể truy vết và checklist phát hành; không nhận bộ lọc R06 hay thuật toán plant kế thừa là phần mới do C viết nếu chưa có log thực tế.

## 2. Chờ và tải đúng output
Khi log kết thúc, ghi status,meanR04/R06,recommendation,runprefix. Đây là đọc sơ bộ, không thay audit. Mở Output của đúng bản đã Save&Run; tải cả r06-summary.json và r06-results.zip. Chỉ tải notebook.ipynb không có đủ raw artifacts. Giữ package gốc gồm manifest.json,notebook,r06-source.zip.bin.

Nếu kết thúc FAILED/INTERRUPTED/timeout: giữ export lỗi, ghi đúng status và số arms; không chọn riêng những ca đã xong để công bố mean5ca. Nếu vẫn RUNNING thì chưa có quyết định R06.

## 3. Unit công cụ mới và audit
User đã báo32passed,1skipped cho suite R06 ban đầu, không phải tests reporter mới. Chạy từ checkout nhánh codex/r06-component-guard với $py trỏ Python virtualenv đã có:

```powershell
& $py -B -m pytest -q -p no:cacheprovider tests/test_report_r06_results.py tests/test_report_r05_results.py
```

Hiện tests mới NOT RUN. Không cài thêm dependency hoặc tự chạy benchmark để kiểm reporter. Figures mới chưa render/kiểm trực quan; các fixtures export dùng stub có nhãn rõ trong thư mục test tạm.

Sau khi tải đủ output, dùng lệnh audit đã chuẩn bị trong team/R06_HANDOFF.md. Đặt $downloads và $package tới thư mục thực tế; output phải là thư mục mới:

```powershell
& $py -B -m team_tools.audit_r06_results --summary "$downloads/r06-summary.json" --results-zip "$downloads/r06-results.zip" --source-zip "$package/r06-source.zip.bin" --package-manifest "$package/manifest.json" --output artifacts/r06-kaggle-audit-01
```

Audit verify ZIP/source/input/10arms, không chỉ đối chiếu summary với chính nó. Không sửa status bằng tay để reporter chạy. Trường hợp tải summary từ chính ZIP phải ghi rõ equality nội bộ, không gọi là nguồn độc lập.

## 4. Xuất report từ audit VERIFIED
Nếu audit VERIFIED và tests công cụ mới không lỗi:

```powershell
& $py -B -m team_tools.report_r06_results --audit artifacts/r06-kaggle-audit-01/audit.json --output artifacts/r06-kaggle-report-01
```

Output: R06_RESULTS.md/json,guard_diagnostics.csv,loss_delta.png,component_delta.png,export_manifest.json. Xem hai PNG: nhãnR06−R04,5ca đúng thứ tự,thanh âm là loss giảm; component plots có scale riêng. CSV counters không có đơn vị Wh. Source hashes và input-audit hash ghi trong manifest. Reporter kiểm consistency record; raw provenance vẫn do bước audit chịu trách nhiệm. Không dùng nó để tự xác thực audit.json tùy ý.

Đóng góp B/C là biến raw evidence thành kết quả inspectable và kiểm composition của tài liệu/ảnh/table, không dùng 'export thành công' thay 'controller cải thiện'.

## 5. Quyết định đã khóa

| Gate | Điều kiện | Nếu không đạt |
| --- | --- | --- |
| relative_mean_loss_reduction | (meanR04−meanR06)/meanR04 ≥0.001 | KEEP_R04 dù mean giảm nhỏ hơn0.1% |
| per_case_total_loss_regression | mỗi delta loss ≤1e-7 | KEEP_R04 |
| per_case_comfort_regression | mỗi delta weighted comfort ≤1e-6 | KEEP_R04 |
| activation | có pressure trim | KEEP_R04 |
| rank_change_activation | có thay row R06 | KEEP_R04; full không thay là no-op |
| source_and_input_provenance | đủ dữ liệu và audit nguồn | Thiếu/bất nhất→INCONCLUSIVE |
| component_guard | count hợp lệ,accepted==rank_changed,OFF->ON=0,4maxincrease=0 | Không promote; audit diagnostic lỗi cần điều tra |

ELIGIBLE_FOR_REVIEW là đủ điều kiện xem xét, không tự là human approval hoặc leaderboard gain. Không sửa ngưỡng theo kết quả, không chọn climate/buildingID để chỉ nộp phần thắng. Bộ DEV-SMALL đã dùng để chọn hướng, không còn là holdout độc lập. Không gộp trial R01/R04 và R04/R06 thành một thử nghiệm cùng snapshot.

## 6. Ba đoạn báo cáo dùng theo evidence

**Chưa đủ:** “Đối chứng R04/R06 chưa có đủ bằng chứng xác minh. Nhóm giữ R04 làm baseline; chưa kết luận hiệu quả R06.” Điền status,arms,nguyên nhân nếu đã biết; không điền mean đủ5ca.

**VERIFIED/KEEP_R04:** “R06 đã được đánh giá trên5ca,10arms×8640steps với nguồn/input được audit. Candidate không đạt [gate thật], nên nhóm giữ R04. Kết quả cho thấy [diễn giải có evidence], thay vì giả định bộ lọc cục bộ luôn cải thiện dài hạn.” Điền mean,delta,từngca,counters và giới hạn; nếu no-op nói rõ. Kết quả âm là đóng góp thực nghiệm nếu được ghi đúng.

**VERIFIED/ELIGIBLE_FOR_REVIEW:** “R06 giảm mean DEV-SMALL [số audit]% so với R04 và đáp ứng các ngưỡng đã khai báo. Phạm vi kết luận là trial hiện tại trên tập phát triển; chưa chứng minh cải thiện holdout/leaderboard hoặc safety. Nhóm xem xét phát hành theo quy trình.” Không gọi là state of the art, không lấy số tiết kiệm từ paper.

Các dấu ngoặc là chỗ trống chờ evidence, không phải kết quả hiện có. Báo cáo chỉ ghi phần cá nhân trực tiếp kiểm/viết/chạy khi có log; phần AI hỗ trợ và nguồn kế thừa giữ rõ.

## 7. Bàn giao khi nhóm dừng kỹ thuật
Lưu commit/sourceZIPhash,runprefix,status,10arms,từngca,7gate,mean/components/meters,counters,walltime/CPU riêng. Ghi unit files và skips,những việc NOT RUN,quyết định giữ/promote chờ review,notebook controlhash và Kaggleversion/score nếu có. Cập nhật Notion cùng hồ sơ và DEVELOPMENT_LOG sau audit; raw artifacts/private paths giữ local. Giữ bản R04 đã có evidence để nhóm nộp/bảo vệ nếu R06 thất bại.
