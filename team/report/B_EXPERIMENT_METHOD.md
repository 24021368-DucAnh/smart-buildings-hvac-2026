# B — Phương pháp đối chứng và kiểm chứng kết quả

Đây là protocol đã dùng cho trial đang chờ, không phải kế hoạch mở benchmark
mới. Source chính: [runner](../../team_tools/run_nmindui_r05.py),
[core](../../team_tools/run_nmindui_pressure.py),
[manifest](../../configs/benchmark_manifest.yaml),
[auditor](../../team_tools/audit_r05_results.py).

## 1. Câu hỏi và thiết kế can thiệp

Hỏi: thay fan term lúc xếp hạng sang pressure sau trim có giảm loss chính thức
so với R04 trong cùng bộ phát triển mà vẫn đạt comfort/regression guardrail?
Baseline là team3_flow_pressure_r04; candidate team3_post_trim_rank_r05.
R01/R04 là đối chứng trước đó, không được ghép baseline từ run trước vào R05.
Thiết kế yêu cầu hai arm của trial R05 dùng cùng snapshot, simulator, reward, dữ liệu và runtime.
Đây là đối chứng theo cặp kịch bản; không phải randomized trial hay thống kê
trên nhiều seed. So sánh chỉ cô lập thay đổi code đã chủ đích, còn trajectory
sau đó có thể khác. Không tuyên bố định danh nhân quả từng thành phần từ tổng số.

## 2. Bộ dữ liệu và ngân sách đã khóa

| Kịch bản | Vai trò |
| --- | --- |
| building_train_1/fairbanks_1 | DEV-SMALL, khí hậu lạnh |
| building_train_2/denver_8 | DEV-SMALL |
| building_train_4/phoenix_8 | DEV-SMALL, nóng khô |
| building_train_5/atlanta_6 | DEV-SMALL |
| building_train_7/singapore_6 | DEV-SMALL, nóng ẩm |

Mỗi policy chạy 8640 bước/ca, timestep 300 giây: horizon 30 ngày mô phỏng.
Năm cặp là 10 arm. Một worker/thread, không retry tự động; timeout 1800 giây
mỗi arm và ngân sách batch 14400 giây. Preflight 288 bước chỉ kiểm đường chạy,
không đủ kết luận gain toàn horizon. DEV-SMALL không đại diện mọi building×weather
và không là holdout. Không mở holdout trong công việc này.

Trial đang dùng source e38b916721a05c2c69804b0f41968fd194171ce5;
source ZIP SHA-256 2a98842da4610d740899e82c3bb2df8baa7761a328fc94baaa892bb26785be7e.
Kaggle tạo snapshot riêng từ payload này; source commit khác snapshot commit
là thiết kế dự kiến. Nhánh code/docs mới không thay payload đang chạy.
Python 3.12 và dependencies được khóa trong gói. CPU, worker/thread và packages
thực tế phải lấy từ export, không suy từ cấu hình UI hoặc lần chạy cũ.

## 3. Metrics và quyết định

Với ca i và policy p, `L_i,p = abs(total_reward_i,p / 8640)` theo harness.
`mean_p = sum_i L_i,p / 5` (trọng số đều các ca).
`delta_i = L_i,R05 - L_i,R04`; âm là tốt hơn.
`gain = (mean_R04 - mean_R05) / mean_R04` nếu mean_R04>0.
Không nhầm gain fraction 0.001 với 0.001%: 0.001 tương đương 0.1%.
Weighted comfort/cost/carbon được tính bằng scorer chính thức từ summary/CSV
đã bound, không lấy surrogate dispatch cost làm loss hoặc ghi lại reward mới.

| Gate | Ngưỡng cố định |
| --- | --- |
| Mean loss | Gain ≥0.001 (0.1%) |
| Từng ca | Delta total loss ≤1e-7 |
| Comfort | Delta weighted comfort loss mỗi ca ≤1e-6 |
| Activation trim | Có trimmed_plans>0 trong các arm |
| Provenance | Nguồn, input và strict assembly hợp lệ |
| Activation rank | Có rank_changed>0 trong candidate |

Bổ sung điều kiện bằng chứng: guard=0; cả hai arm có trim counter nguyên hợp
lệ và fan/flow diagnostics hợp lệ; candidate có
`0≤off_to_on≤rank_changed≤rank_evaluations≤AHU_ON+AHU_OFF`.
Offline audit kiểm max_flow_relative_error≤2e-6. Đây là diagnostic native flow,
không tự chứng minh sai số của mọi action sau encode.

Đủ bộ có thể VERIFIED nhưng KEEP_R04. ELIGIBLE_FOR_REVIEW là đủ điều kiện
review kỹ thuật, không là tự động release. INCONCLUSIVE không có mean đầy đủ;
không lấy các arm hoàn tất để công bố mean của cả suite.

## 4. Chuỗi kiểm chứng có thể tái lập

1. Giữ nguyên summary và results ZIP tải từ cùng trial; lưu package gốc local.
2. Dùng trusted local manifest và notebook của đúng package để pin source ZIP.
   Hash tự nhất quán từ file không rõ nguồn không đủ để tạo trust mới.
3. Auditor so byte summary ngoài/trong ZIP, source manifest, shared scoring
   modules và input hashes từng ca; kiểm receipt/diagnostics/CSV của từng arm.
4. Chỉ stage các ZIP entry hợp lệ; đường dẫn tuyệt đối Kaggle trong receipt được
   kiểm như chuỗi. Không sửa raw receipt để qua assembler, không mở đường dẫn đó.
5. Tái dùng strict assembler và scorer, kiểm đủ roster/10 arm/8640 bước, tính lại
   sáu gate và quyết định. Guard đã bound được xử lý trước các counter phụ.
6. Reporter chỉ đọc audit R05 VERIFIED, kiểm số học và bindings rồi xuất bảng,
   hai ảnh và manifest hash. Mở ảnh thật để kiểm layout sau khi user chạy.

Lệnh cụ thể: [audit guide](../R05_RESULTS_AUDIT_GUIDE.md),
[report guide](../R05_REPORT_GUIDE.md), [handoff](../HANDOFF_20261210.md).

## 5. Tình trạng bằng chứng và việc B còn chờ

User chạy tám file unit trên 7538559: 73 passed, 1 skipped, 47 subtests passed;
fixture có audit → reporter và các ca tampering/missing/guard. Skip schema vì
thiếu nbformat. Hash receipts và source được đối chiếu, nhưng đây chưa phải audit
R05 thật. [Biên bản](../research/nmindui_20261209/R05_OFFLINE_UNIT_EVIDENCE.json).

R05 export PENDING. Sau khi nhận, ghi prefix, source/snapshot, thời gian, arm
count, lỗi và từng gate. Không thay ngưỡng sau khi xem số; không chạy lại âm
thầm để chọn run tốt nhất. Nếu có lỗi hạ tầng, giữ run lỗi và ghi lý do/rerun
riêng do user thực hiện. Không dùng Ollama/GPU cho protocol CPU này.
