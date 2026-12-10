# B — Kiểm chứng auditor R06 bằng lỗi có chủ đích

Ngày10/12/2026. User vừa báo reporter suite29passed,32subtests passed,14warnings trong1.23s. Đây là USER_REPORTED, không có receipt/JUnit bound source; xem R06_REPORTER_USER_UNIT_EVIDENCE.json. Cảnh báo PyparsingDeprecationWarning xuất từ Matplotlib cũ; không cần đổi dependency trong lúc payload Kaggle đang chạy.

## Vì sao còn cần kiểm auditor?
Reporter đọc audit.json rồi kiểm consistency/bảng số. Nếu raw receipt/ZIP bị thiếu hoặc metadata sai nhưng auditor vẫn xác nhận, reporter không thể tự xác thực nguồn gốc. Do đó có hai tầng riêng: ZIP/source/inputs→auditor, rồi auditrecord→reporter. Reporter tests vừa chạy phủ tầng sau, chưa phủ đầy đủ lớp kết hợp R06 ở tầng đầu.

Bổ sung tests/test_audit_r06_results.py với producer fixture adapted từ test_audit_r05_results.py. Nó tạo sourceZIPfake có hash các dependency thật,rawreceipts/meters/reward giả,không gọi controller/simulator. Dữ liệu chỉ sống trong temporary directories của tests. Mean giảm14% trong fixture là số cố ý dựng, tuyệt đối không là gain R06 hoặc evidence đưa report.

## Ma trận lỗi đã chuẩn bị

| Ca fixture | Mục tiêu kiểm | Kết quả mong đợi khi user chạy |
| --- | --- | --- |
| Full5ca/10arms/8640steps,guard counters hợp lệ | Luồng rawZIP→audit→reporter R06 cùng policy/schema | VERIFIED/ELIGIBLE_FOR_REVIEW của fixture,reporter nhận; không là score |
| Full nhưng rank_changed=accepted=0 | Tách full execution với hiệu quả thuật toán | VERIFIED/KEEP_R04,rankactivationfalse,mean vẫn có |
| Bỏ run.json của arm10 | Không công bố mean full khi thiếu arm | INCONCLUSIVE,mean=null,cases.csv không córows |
| Thêm newline source-manifest.json | Bind đúng bytes nguồn, không chỉ JSONfields | INCONCLUSIVE |
| Receipt branch sai,receipt/index hash được cập nhật | Check snapshot identity sau hash verification | INCONCLUSIVE,error nhắc branch |
| Xóa component_guard/thêm gate/đổi bool thành1 ở summary+report | Exact7gate và typeboolean | INCONCLUSIVE |
| Summary tự khai gain99% | Check số tái tính từ rawresults | INCONCLUSIVE |
| OFF→ON=1 hoặc accepted mâu thuẫn | Giữ hợp đồng R06 | INCONCLUSIVE; không công bố mean |
| Maxcoilincrease=1e-15 | Không dùng tolerance dương cho dominance | INCONCLUSIVE |
| Counterbool thay integer | Không chấp nhận bool là sốcount | INCONCLUSIVE |
| Đổi SOURCE_MANIFEST literal và rehash notebook bên ngoài | Package metadata/literal cần khớp | INCONCLUSIVE |
| Guardfallback trước diagnostics khác đầy đủ | Không che sự kiệnguard bằng lỗiphụ; luôn restoreprofile | INCONCLUSIVE/KEEP_R04,1arm verified,guardrecord lưu |

Các ca semanticdiagnostics sửa lại SHAdiagnostic→summary→receipt→index để tránh test chỉ thất bại vì stalehash. Ca branch cũng refresh receipthash. Các ca missing/hash/schema chủ đích dừng ở lớp sớm hơn. Mỗi test kiểm inputsummary/results/sourceZIP bytehash không đổi sau audit.

## Counter không phải phép đo vật lý
accepted==rank_changed và OFF→ON=0 kiểm tính nhất quán do controller báo. Bốn maxincrease=0 kiểm báo cáo điều kiện tại trạng thái đang thăm. Đây không là đo độc lập comfort/meter thật hoặc xác suất policy cải thiện. Phần đó cần fullpairedrollout và rawmeter/rewardcomponents, sau đó audit. Bộ test không xác minh simulator đúng hay hiddenleaderboard hợp lệ.

## Trạng thái và lệnh cho user
Newaudit tests NOT RUN. Agent chỉ đọc source/AST/review; không tự chạypytest,install,benchmark hay inference. Suite reporter trước đã USER_REPORTED_PASSED không tự chuyển thành pass cho suite mới.

```powershell
& $py -B -m pytest -q -p no:cacheprovider tests/test_audit_r06_results.py tests/test_audit_r05_results.py
```

Chạy từ checkoutR06,virtualenv dự án như trước. Gửi nguyên output và git rev-parse HEAD. Không cần chạy lại Kaggle hoặc đổi sourceđangchạy. Nếu tests fail thì sửa fixture/auditor theo evidence, không bỏ test hoặc sửa threshold để đạt. Không đổi controller dựa vào kết quảsynthetic.

## Những việc tiếp tục độc lập cho nhóm
A đọc và kiểm ví dụ scorer/flow trong A_R06_GUARD_WALKTHROUGH.md, đối chiếu fixture và giải thích same-state với trajectory. B kiểm hai tầng ZIP→audit→report,ghi scope/skip/warnings/source hashes; cập nhật đây khi user chạy. C chuẩn bị bảng runID/notebookversion/commit/hash/score và dùng C_R06_RESULTS_PLAYBOOK.md để điền đúng case khi realoutput về. Cả nhóm chuẩn bị phần hỏi đáp vì sao công bố negativeR05 vẫn có giá trị thực nghiệm.

Không tạo R07 hoặc tune controller trong mốc này. Việc này tăng độ tin cậy phép kết luận, chưa làm tăng leaderboard. Tài liệu/code/test có Codex hỗ trợ; không tự gán giờ công/công trình cho từng người khi chưa có log thực tế.
