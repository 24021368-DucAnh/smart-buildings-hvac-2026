# Hồ sơ học phần B cập nhật — 12/12/2026

## Phạm vi và phần mới

Git đã fetch lại; không có numerical commit mới sau723a254 trong lượt này.
Đã bổ sung chương19 vào cùng hồ sơ Notion B, ghim điều hướng ở trang gốc.
Các chương01–18 và snapshot106df1c vẫn bảo lưu làm lịch sử, không đổi nguồn
của các receipt cũ. Không thay quyền chia sẻ hoặc tạo root trùng.

Chương19 có5trang, gồm diễn giải hệ thống, công thức từng biến, walkthrough,
câu hỏi tự kiểm và phần đóng góp trong phạm vi B. Code nguyên văn trong
mục thu gọn:5modules/609dòng, có SHA/revision và links source cố định.

| Trang | Nội dung và đầu ra đọc hiểu |
| --- | --- |
|19.1| Bản đồ Git và runtime zone→AHU→plant→reward; lịch sử baseA/B trước nmindui; phân biệt nhánh với main |
|19.2| Earned-margin credit, targetband so bandthật, guard/reset và component arithmetic; vì sao R20gain nhưng failcomfort |
|19.3| R22thermal rollout/CEM/terminaldebt; R23normalization, Gaussian expectedshortfall, approximateoccupancyweights và explicitmodes |
|19.4| Evaluator/runner/sourcepins/CSV/gates, ba mức evidence và attribution; R23prospectiveprotocol khác strictR20 |
|19.5| Timeout: publicgateway thành công không bảo đảm hiddenevaluation đủ nhanh; runtimeprofiling và phạm vi fileparquet |

## Những điểm B phải giải thích chính xác

- R20/earnedmargin thích nghi cơ chế CtrlX lên nmindui/R04 với guards; không
  nhận phát minh earnedmargin hoặc quy gain riêng cho từngguard chưaablate.
- Targetmargin không là actualtemperature; phục hồi target không reset
  thermalstate. Sourceguardlimitations khác với event-levelcausalrootcause.
- R23 q_z hiện là normalizedcapacity/departure proxy với countpositivegate,
  không giải exactposterior conditioned on mỗi giá trị tổngcount. Gaussian
  scale chưa calibration; analyticexpectation đúng dưới giả định không làm
  occupancy/dynamics đúng ngoài mô hình.
- R23runner giữ original_strict_comfort_rule_passed và dùng exploratory
  prospective bound max(5%baselinecomfort,1e-5), meancomfortnotworse và
  meancost/carbondecrease. Không dùng protocol mới để relabelR20. Hai caR23
  hoàn tất qua strictlimit cũ nhưng chưa có fullrosterverdict.
- Tắt regret riêng có thể về R22, không nhất thiếtR04; featureflagparity phải
  theo đúng tầng kế thừa và cấu hình horizon.
- Source/equations/implementation là kiến thức thuộc phạm viB cần nắm,
  không chứng minh cá nhân viết toànmodule. AIassistance/humanhoursunknown
  giữ đúng lịch sử; mỗi tác giả cần worklog nếu nhận phần trực tiếp.

## Lỗi R23 mới xác minh

[R23 version381420745 log](https://www.kaggle.com/code/dxngcm/team3-r23-expectedregret-m43/log?scriptVersionId=381420745)
đã đọc trực tiếp: Successfullyran848.1s, một caAtlanta_2,8641reportedsteps,
823s simulation. SubmissionsDetails cùngversion ghi NotebookTimeout và
exceededallowedruntime. R20version381305035Succeeded/public0.00949 cũng được
đọc trực tiếp; không còn chỉ dựa ảnh cho trạng thái này.

[Receipt cập nhật](R23_TIMEOUT_20261212.json) ghi rõ failurestage và giới hạn.
Competition công bố cap9h; “9hago” không đo runtime. Chưa có hiddenlogs để
xác định exactelapsed/case/stack. CEM có thể xử lý tới32×3×12=1152modelstages
mỗi eligibleAHUdecision, vectorized; đây là scalingrisk, chưa profile hotspot.
Không đổiGPU hoặc submit nguyênM43 để gọi là fix.

Localparquet946B có PAR1 header/footer, hash đã lưu; nội dung chưa decode do
venv thiếuparquetengine, không cài thêmdependency. SizekhớpoutputUI không
chứng minh remotebyteidentity hoặc hiddenrun đã hoàn tất. Không đưa fileparquet
hoặc rawprivateUI dump lên Git.

## Nguồn code cố định

- R20:9447cf5 — team/research/nmindui_20261209/earned_margin.py,62dòng.
- Snapshot43d7a91: economic_horizon.py255dòng; expected_regret.py173dòng;
  team_tools/run_nmindui_r23.py72dòng; team/evaluate_nmindui_r23.py47dòng.
- [Bản đồ15nhánh](TEAM_PROGRESS_20261212.md) và
  [R20diagnosis](R20_DIAGNOSIS_AND_NEXT_20261212.md) là bằng chứng kế tiếp;
  numericalsource trên các nhánh riêng, không tự merge main.

## Kiểm tra và giới hạn của lần cập nhật

Năm trang đã lưu và fetchreadback. Nămcodeblocks khớp Git sau chuẩn hóa
newline;609dòng tổng. Independentstaticreview không có Critical/Important
hoặc readabilityblocker; không thay liveUIcheck của reviewer. Kiểm toán
nội dung/source không là simulatorbenchmark, gain hoặc parquetcontentaudit.

Không sửa controller, không mởbenchmark, khôngresubmit, không tạo prediction
notebook mới. Chỉ tài liệu/receipt đã cập nhật; R04baseline, R20bestknownscore,
R23failedtimeout/noscore, goal0.00938 chưa đạt.

