# Tiếp quản R18: nguồn, cơ chế và thứ tự kiểm chứng — 11/12/2026

## Quyết định hiện tại — thay thế khuyến nghị trước pilot

**DỪNG R18 trên simulator/cấu hình DEV đang pin.** R04 vẫnbaseline. Không mở
Atlanta/full, khôngpromote, chưa có cải tiến điểm hoặc controller mới trong phiên.

Phát hiện quan trọng khi đi hết nguồn count: ZoneOccupant bắt buộc arrivalwindow
kết thúc trước departurewindow; năm ca DEV đều6/12/13/19,300s,US/Pacific.
Arrivals qua hết giờ12,departures từ13,forcedAWAY từ19; ngày nghỉAWAY. Observation
count lấy building.num_occupants của5phút trước, cache theointerval/zone; delay
không tạo return buổi chiều. Hai count0 ban đêm reset leaving trước arrivals
ngày sau. Do đó delayedreturn khi leaving củaR18 khôngreachable trong giao thức
khôngguard. Syntheticlunchreturn tests đúnghànhvi nhưng không chứngminh cơ hội thật.

Đườngsource đã đọc: randomized_arrival_departure_occupancy.py:50–55,112–166,
285–324; environment.py:1347–1351; simulator_building.py:319–329;
nmindui_original.py:321–334; occupancy_rearm.py:48–56. Reviewđộc lập xác nhận và
rút lại khuyến nghịpilotbanđầu. Không suy kết luận này cho gateway sourcechưa biết.

Pilot02 được usercho phép sau environmentfailure,source1aa2ef9,haiarms2016:

| Đại lượng | R04 | R18 |
|---|---:|---:|
| Mean loss | 0.0382276533884203 | 0.0382276533884203 |
| Weighted comfort loss | 0.000013726191766528201 | 0.000013726191766528201 |
| Weighted cost loss | 0.010787163784142548 | 0.010787163784142548 |
| Weighted carbon loss | 0.0274267633716446 | 0.0274267633716446 |
| Parent release-target zone-steps | 536 | 536 |
| R18 rearm / additional release | — | 0 / 0 |
| Guards | 0 | 0 |

Wall231.9701965s; childwall113.383166974/111.949377059s,
childCPU113.160449474/111.822143373s. RewardCSV byteidentical,
SHA256a0a91d93f6f40cde5ef417ceb4c13565d310e4718f3209771996acef8c2a3eed.
Auditor INTEGRITY_VERIFIED_PILOT_ONLY:195source/5original/5staged inputs;
decision STOP_R18_PILOT_REGRESSION_OR_NO_GAIN,relativegain0,targetactivationfalse.
Loss/comfortbounds pass; không hạgain/activationgate. Không gọi đây là full hoặcLB.

### Thứ tự nghiên cứu sau khi đóng R18

| Ưu tiên | Hướng | Trạng thái và điều kiện trước code |
|---|---|---|
| Chính về đòn bẩy, chưa khả thi để triển khai | Nhu cầu nhiệt ở zone đã release, depth/recovery dưới sharedplant | Design được review và BLOCKED: participantmetadata không chứa occupancywindows; capacityphục hồi chungAHU/pump chưa có lowerbound.536targetzonesteps không chứngminh activeheating hoặc avoidablewatts |
| Dự phòng khả thi về inputs | Adaptive operating-point refinement | Có params/state hợp lệ, nhưng gầnR05/R11 đã yếu; không đủ basis ưu tiênfull hoặc hứa0.00938. Cần active-constraint witness và ablationcoarse/fixedfine/adaptive |
| Dài hơn | Identification/heatdelivery residual theo regime | Không thêmRLSchungchung; cần causalresidual/physicalcapacity evidence để chọn model change |

[Design bị chặn](../../docs/superpowers/specs/2026-12-11-recoverable-vacancy-setback-design.md)
được giữ để ghi lý do bác bỏ, **không phải design sẵn sàngcode**. Không tự bổ sung
hiddenoccupancy từEnvironment.json_metadata vào participantmetadata: official
evaluate.create_building_meta_data:451–469không truyền fieldđó. Không cố viết
modulethànhno-op hoặc thay3bằng12 để có“đónggóp”. Cần rawR15full và execution/
metadata evidence hợp lệ để thu hẹp controllerhypothesis tiếp; chúng chưa có.

Phần dưới giữ lịch sử lập luận trước khi phát hiện nonreachability. Mọi nhãn
R18-first bên dưới đã bị quyết định hiện tại này thay thế.

## Lịch sử: quyết định trước kết quả

Giữ R04 làm baseline. Kiểm R18 trước theo protocol đã chốt; chưa có bằng chứng
mới đủ để bỏ hypothesis này. Không ghép recovery/pulse, không đổi nmindui,
classifier, margin, schedule, simulator hoặc reward trong phép đối chứng này.
Mục tiêu 0.00938 vẫn chưa đạt; DEV không dự báo điểm leaderboard.

Ưu tiên sau nghiên cứu trực tiếp, trước khi xem kết quả mô phỏng R18:

| Ưu tiên | Hướng | Tác động loss còn lại | Khả thi/khác biệt | Comfort, compute và thời gian |
|---|---|---|---|---|
| 1 — chính lúc chưa kiểm reachability | R18: vòng đời departure ledger sau return | Nhắm giảm nhiệt cấp phòng được suy là trống buổi chiều; chưa có effect size | Module nhỏ đã có, tách được R04/R18; câu hỏi khác việc thêm classifier | Rủi ro false vacancy vẫn có; thêm O(Z), pilot 1200s/case |
| 2 — dự phòng nghiên cứu | Release có kiểm khả năng hồi nhiệt và bất định nhiệt | Cùng đòn bẩy heat demand; có thể tránh release sai kéo dài | Chưa có trong R18; khác adaptive empty-confirm và pulse. Cần dữ liệu sai số theo horizon | Không có bảo đảm occupancy; thêm rollout ngắn theo zone, cần thiết kế/test và calibration trước pilot |
| 3 — sau hai hướng trên | Refinement nhỏ quanh operating point | Giảm lượng tử hóa grid; khó kỳ vọng đủ đòn bẩy gas | Chưa có adaptive local mesh trên R04; khác dense-grid copy nhưng gần R05/R11 đã yếu | Thêm dispatch calls; risk proxy–trajectory; không ưu tiên full hoặc hứa điểm |

Không đánh giá dự phòng là controller đã triển khai hoặc có gain. Nếu R18 không
qua, dừng progression; không biến cùng pilot thành tuning set rồi kiểm lại bằng
gate thấp hơn. Chỉ mở thiết kế mới với câu hỏi và ablation riêng.

## A. Checkout và phạm vi kiểm được

GitHub connector và Git xác nhận remote branch `codex/r18-occupancy-rearm`
ở `1aa2ef98ed3efacf60e396f188142dbd0c6e0200`, parent source freeze
`1571519cea4181e843588b0c69cd592beb516a91`. Checkout mới sạch, remote đúng repo;
làm tiếp trên feature branch `codex/r18-takeover-evidence`. Không merge main.

Phiên này là Linux; không kiểm được git status/worktrees hoặc ZIP/venv ở ổ
Windows người dùng nêu. Một checkout R06 cũ khác trong môi trường có untracked
review files được để nguyên. Không coi cloud clone là chứng cứ máy Windows sạch.

Đã đọc 12 file bàn giao được yêu cầu, team/README và các đường điều khiển liên
quan. Các đoạn R07/R08/M29 “đang chạy” là lịch sử. Không có handle job cũ để poll;
không chạy lại R08/R15. Raw10arms R15 chưa có ở checkout này.

Lịch sử trước nmindui được giữ đúng: zone controller A bắt đầu tại
`62b0dde`, sửa reheat `e3dc6fc`, PI/anti-windup `56d2329`, prestart
`e2c9ae5`; B Ridge/data/evaluation tại `429e234`. Sau đó mới tích hợp nmindui
R01 `3ed9a1a`, R04 flow-preserving trim `375cc6d`. Ridge và mọi module A/B cũ
không tự động thuộc executable controller hiện tại. Đây là lịch sử Git,
không suy human hours hay người tự gõ từng dòng.

## B. Nguồn vừa kiểm trực tiếp

| Nguồn/version | Đã đọc và mức bằng chứng | Kết luận dùng được |
|---|---|---|
| [nmindui API](https://www.kaggle.com/api/v1/kernels/pull/nmindui/smartbuildingbynmindui), [V2/376604497](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497) | Public API lấy thành công không login; currentVersionNumber=2, controller cell2 dài30489ký tự exact match local | SHA256 `43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b`; chưa có public update để tách 2×2 |
| [elreyleon V10/379305987](https://www.kaggle.com/code/elreyleon/alifeofavibecoder?scriptVersionId=379305987) | API currentVersion10; code cell2 RegimeHBD/_decide/_switch đã đọc | EMA ngoài trời24h/hysteresis, thay lead settings; không là observer mới. Full notebook-source string SHA256 `714eb6b4cb84b8cf79207a0c960cbe441506d946c4138c21d26ba6ea97610644` |
| [Viet V3/379310412](https://www.kaggle.com/code/vietnguyen1004/smart-buildings-cpu-b-occupancy-explained?scriptVersionId=379310412) | API currentVersion3; FineSearch cell7, LeaveTracker/Occupancy13, GatedRelease15 đọc trực tiếp | Không chỉ confidence rules: GatedRelease dùng boosted-tree model, cần provenance/calibration weights riêng. Notebook-source string SHA256 `6cf8993124ded99a1fce0d914ce9b983ea631b0439ef44252a2278a4d932bb6b` |
| [M29 version381130148](https://www.kaggle.com/code/dxngcm/team3-r15-recoveredpulse-m29?scriptVersionId=381130148) | Một public pull bị HTTP403, không lặp | Chưa bind executable source remote; score0.00952 vẫn user-reported |
| [Supervisory source](https://github.com/AsteriosPanoras/supervisory-layer-hvac/tree/e960fa387f2275c30ee3bb1e41e223aa937e9943) | README, layer/official_interface/official_interface_supervisor_template.py, ROS/TR learning/decision đọc trực tiếp | Apache2 LICENSE riêng; không chạy reproduction hoặc dùng điểm controller riêng |
| [Stop-heating source](https://github.com/MorS1337/sb26-stop-heating/tree/197f2493f8dd8a78712036af203cf570d9fbb5c0) | README, policies/ctrl_w5.py và ctrl_x.py: _release_active/_band/_lead_band/_learn/_select_gain | Apache2 LICENSE riêng; có nhiều cơ chế, không lấy tổng gain13modules làm gain của một thay đổi |
| [Zonal source](https://github.com/abdullahcengil/training-free-hvac-sb26/tree/8b0199b7d740f0bf8d9f96523c62676c12d8eef7) | README, frozen/zonal_v16f.py: _identify/_identify_m2/_risk_margins/_recovery_hours/_empty_day | Apache2 LICENSE riêng; online identification/delay/slab là prior art, tác giả báo cả blind failures |
| [Official HEAD](https://github.com/smart-buildings-2026/starter-kit/commit/1fb75606d12e016463fbc63de704967c5b2bf9d5) | GitHub API current HEAD vẫn1fb75606; local tracker dùng reward_response.total_occupancy | Không có upstream update vừa phát hiện; chưa kiểm deployed gateway binary/source |

Hai notebook mới không có license field trong response vừa lấy. Không suy license
của chúng từ nmindui hoặc từ việc API public. Không chép code/weights mới vào repo.
Các SHA notebook-source trên là hash UTF8 của blob.source, không phải hash file
JSON response hoặc control hash.

### Discussion và bình luận hiện tại

Đọc live [recent comments](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion?sort=recent-comments)
và [most votes](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion?sort=votes).
Đã đọc bài và phần bình luận được render ở các thread sau; không gọi search
snippet là nội dung bài. Không chép nguyên discussion vào Git.

| Thread | Nội dung trực tiếp ảnh hưởng quyết định | Mức kiểm |
|---|---|---|
| [765147](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/765147) | Model6coefficients/zone, floor-plan prior và RLS; tác giả nói sẽ mở code sau15/01/2027, có thất bại BOPTEST | Bài,0comments; paper full HTML §§4,B.11,B.14,B.16 đã đọc; chưa code/reproduce |
| [759041](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759041) | Hai comments phân biệt rõ controller riêng0.00944 với code paper; comfort rules có thể mất LB dù local tốt | Bài+2comments, source liên quan đọc; kết quả là tác giả báo |
| [759104](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759104) | Readiness/release/frost, heat-delivery thay vì chỉ control law; bình luận nêu giới hạn đóng băng và hỏi generalization | Bài+2comments, source đã đọc; oracle per-zoneoccupancy~3% là tác giả báo, không effect size R18 |
| [759140](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759140) | Online5parameter/zone, delay/slab,8blindrounds có failures; cố định nước350K | Bài,0comments; source đã đọc, không reproduce |
| [762743](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/762743) | Cold/gas có thể chi phối residual loss; margin/precondition sweep tác động nhỏ | Bài+2comments; không nhận xét của commenter là kết quả nhóm |
| [758733](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/758733) | Lịch holidays rỗng; observed-count fallback không cần infer date | Bài+4comments hiển thị; không có host ruling giải quyết lịch ở phần đã đọc |
| [761628](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/761628) | Host thông báo patched round2/resetLB; comments hỏi frost/seed/holiday chưa có câu trả lời đủ | Bài+5comments hiển thị, không là deployed SHA attestation |
| [760185](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/760185) | Version đang deploy vẫn cần xác minh; nested replies cảnh báo CV/overfit và reducedsim sai số2.5–3% | Bài+top-level và8nested replies đã mở; không có host attestationSHA trong phần đọc |
| [749531,21votes lúc đọc](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/749531) | Host yêu cầu physically consistent; accounting gain không chứng minh điều khiển | Bài+8comments hiển thị; các số trước patch có phạm vi lịch sử |
| [752678,6votes](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/752678) | Host cấm replay default occupancy seed, final đổi seed | Bài+1hostcomment. Chỉ observed history hợp lệ cho inference |

Không nghiên cứu bài nhiều vote không liên quan như medals/deadline để đủ số
lượng. Không chọn billing exploit hoặc seed replay làm đóng góp chính/phụ.

## C. Đối chiếu cơ chế, không chỉ tên thuật toán

### 1. Thermal identification và planner

1. Shieh/Fu arXiv2611.33656v1 §§4,B.11:6hệ số/zone, RLS với clipped residual,
   slow mass và bias; planner đảo heat interval hai bước rồi map sang plant.
2. Lợi ích thống kê là học đáp ứng từng building và sửa disturbance; vật lý là
   tính heat cần đủ thay vì giữ quá nhiều dự phòng.
3. Cần map/zone temperatures/commands/outdoor/count/schedule và causal history;
   có prior/global constants đã chọn trên development, không “không dữ liệu” tuyệt đối.
4. Metadata/sensors tương ứng của nhóm có; không có forecast hoàn hảo hoặc slab
   measurement. Slab phải là estimate, command heat không phải meter thật.
5. Nmindui _observe đã có online gain/load/mode-step/noise và delayed replay.
6. Khác biệt cụ thể: _observe không có multi-feature covariance RLS; _step_model
   không có envelope coefficient riêng học online. Đây là khác cấu trúc, chưa là lỗi.
7. Model bias có thể làm tốn heat/recovery; nhưng comfort hiện chỉ~1.41% mean
   DEV cũ, nên giảm prediction MAE không tự chứng minh giảm phần gas lớn.
8. Không transplant RLS. Nếu làm tiếp, hỏi sai số heat-delivery có hệ thống ở
   saturation/recovery và kiểm gain/load identifiability từ transition hợp lệ trước.
9. Bác bỏ nếu residual calibration không giảm bias ngoài dữ liệu fit hoặc paired
   control không giảm weightedloss/vi phạm comfort. Ablate update và prior riêng.
10. Model/RLS/delay/slab là kế thừa ý tưởng; nhóm chỉ nhận câu hỏi và adaptation
    được kiểm. Paper/source khác không tái lập trong phiên này.

### 2. Occupancy release và hồi nhiệt

1. CtrlX _release_active giải phóng whole-building empty-day; Viet cell15 dùng
   boosted-tree vacancy gate; R18 là ledger lifecycle, không phải hai controller đó.
2. Giảm heat delivery khi không có người; tín hiệu nhiệt người rời đi giúp định vị
   nhưng bị envelope/disturbance và sensor delay gây nhiễu.
3. R18 cần count raw integer, innovation/sensitivity, samples, census và estimate
   hiện có; không offline weights. Viet gate cần model/feature schema/training riêng.
4. Nhóm có count và delayed zone temperatures. Không có CO2/PIR/per-zone count;
   total count một mình không xác định phân bố người. Không mở oracle khi inference.
5. _sense/_targets đã inference vacancy,1h empty-confirm, release bands;
   adaptive empty-confirm/recovery có ở nhánh đồng đội. Không triển khai lại chúng.
6. Khoảng thiếu R04 cụ thể: _sense đặt day_off trên delayed return; nhánh classifier
   return sớm khi day_off và giữ latch đến hai count0. occupancy_rearm._sense bỏ
   đúng latch đó cùng ledger cũ, _targets đếm release-target sau return.
7. Afternoon heat có thể bị bỏ lỡ; tỷ trọng gas77.62% là ưu tiên trên DEV cũ,
   không phải toàn bộ gas thuộc opportunity này.
8. R18 giữ classifier, xóa toàn credit/released; fresh departures mới được xét.
   Dự phòng sẽ giới hạn duration/depth release theo khả năng hồi nhiệt và error
   bound, không giữ stale credits hoặc học xác suất từ count giả làm nhãn thật.
9. Bác bỏ R18 theo gates đã chốt; rearm_events>0 một mình không đủ. Bác bỏ dự
   phòng nếu hồi nhiệt dự báo không có coverage hoặc tăng cost/comfort vượt gates.
10. Classifier, signature, capacity, thermal model kế thừa nmindui. Ledger reset
    và nghiên cứu/ablation R18 thuộc dòng nhóm đã có trước tiếp quản, không nhận
    là code mới của phiên này hoặc phát minh occupancy inference.

### 3. Supervisory start/pressure, weather regimes và local refinement

1. Supervisory source OfficialK07Policy học tau từ gap giảm trong1h, dùng
   tau*log(D/Dstar) để start; TR đáp ứng requests với guard. elreyleon đổi lead
   theo outdoorEMA. Viet FineSearch mở41+1supplytargets và tối đa6mixes.
2. Start có thể tránh overhead ventilation hoặc thiếu hồi nhiệt; refinement có
   thể giảm discretization error. Lợi ích phụ thuộc loss baseline còn ở đâu.
3. Cần temperatures/clock/actuators và lịch sử, không future weather; refinement
   thêm compute mỗi AHU. Tác giả có bounded constants/training không đồng nhất.
4. Nhóm có các inputs này. Không có quyền infer weather station/date hay replay seed.
5. Nmindui đã learned lead_scale, mass/delay/model-based dispatch; R04 đã trim
   pressure bảo toàn flow. R09zonal/R10mass prestart pilot âm; R05posttrim ranking
   full âm, R11redispatch gain nhỏ dưới gate. Return consistency đã có R03.
6. _dispatch chỉ grid cố định; không adaptive mesh. Đó là khoảng thiếu có thật,
   nhưng không chứng minh đây là bottleneck. R05 đã cho thấy rerank không đủ.
7. Grid gần nghiệm có thể giảm fan/reheat; sharedpump/storage và model mismatch
   có thể xóa gain proxy. Không gọi same-state domination là trajectory guarantee.
8. Nếu làm, giữ winner R04 và OFF; refine một local cell theo equations hiện có,
   cap calls, phục hồi grid finally và flagoffidentity; không chép densegrid constants.
9. Dừng nếu winner ít đổi/overhead lớn hoặc pairedloss không qua. So coarse/fine
   cùng objective, không ghép observer/occupancy mới để tránh lẫn nguyên nhân.
10. Pressure reset/optimal start/refinement có prior art; contribution chỉ là
    thiết kế bounded adaptation và evidence riêng, không toàn controller gain.

### Bảng chống làm trùng

| Hướng | Phân loại với repo | Quyết định |
|---|---|---|
| Delay replay, online load/gain, slab estimate | Đã có nmindui | Không thêm RLS chỉ vì tên |
| Flow-preserving pressure trim | Đã có R04, DEV audit | Giữ baseline |
| Posttrim ranking/redispatch | Đã thử R05/R11, không qua | Không làm lại cùng proxy |
| Water reset/anticipatory boost | R07/R08 full âm | Không sweep hằng số tiếp |
| Zonal/mass prestart | R09/R10 nhánh riêng âm | Không gọi weatherlead là hướng hoàn toàn mới |
| Adaptive empty-confirm/recovery/pulse | Có ở nhánh đồng đội, R15 có regression | Không quy gain reported cho phiên này |
| Ledger rearm | Đã triển khai R18, chưa có control evidence | Pilot chính |
| Vacancy gate model như Viet | Chưa có, cần weights/data/license audit | Không transplant |
| Release theo horizon error/recovery | Chưa có trong R18 | Dự phòng nghiên cứu, cần design mới |
| Adaptive local mesh | Chưa có nhưng gần hướng yếu | Ưu tiên3 |
| Seed replay/accounting bug | Không phù hợp | Loại |

## D. Paper: nguồn và phạm vi

Đã đọc [arXiv2611.33656v1 full HTML](https://arxiv.org/html/2611.33656v1),
không chỉ abstract. Những chi tiết identification/planner ở trên là từ paper,
không phải source controller bí mật. Các tỷ lệ paper là author-reported;
không đánh đồng reduced-order ablation với full official run của nhóm.

SciSpace search và extract mới cho:

- [Model Predictive HVAC Control with Online Occupancy Model](https://scispace.com/papers/model-predictive-hvac-control-with-online-occupancy-model-kdsgsmojzh9c): có thermal properties, local weather predictions và stochastic occupancy tự cập nhật; extract không đủ sensor inventory/uncertainty/calibration/ablation để reproduce. Chỉ dùng làm research framing.
- [Online thermal estimation, control, and self-excitation of buildings](https://scispace.com/papers/online-thermal-estimation-control-and-self-excitation-of-2460772i9w): UKF/covariance và excitation từ topology/temperature/weather, có giám sát tham số bởi người; không chứng minh occupancy observability hoặc safety guarantee. Không đưa active excitation vào R18.

Đã đọc source repositories ba paper competition như liệt kê; chưa reproduce
số của tác giả hoặc chạy BOPTEST. Không gọi Context7 vì phiên này chưa cần API
docs mới; tên công cụ không phải bằng chứng khoa học.

## E. Design đang được kiểm

Design R18 gốc: docs/superpowers/specs/2026-12-11-r18-occupancy-rearm-design.md.
Không thay design sau khi nhìn pilot. Với count đã delay, đặt
`delta = count_(k-1) - count_(k-2)`. Khi delta>0 và đã leaving, parent latch;
R18 thực hiện `departures=0, released=False, day_off=False, leaving=False`.
Lần giảm sau vẫn đi qua classifier cũ. Mô hình kế thừa:

`T_next=(T+g*(Q+G*S+load+c*M))/(1+g*(G+c))`.

T tínhK, Q/load tínhW, G/c tínhW/K, g tínhK/W mỗi bước300s. Innovation được
đồng bộ với command k−2; không thêm learner update. Thay đổi nằm duy nhất
occupancy_rearm.py; evaluator/builders/auditors hỗ trợ kiểm, không tạo gain.
Flagoff/reset/sensorfail/return-target/capacity-two ledger có tests cụ thể.

Fairbanks2016,600s/arm,1200s total,1worker/thread,no retries: gain>=0.1%,
delta total loss<=1e-7, delta weightedcomfort<=1e-6, releasedtargetzone-steps>0,
zero guards và source/input/receipt integrity. Atlanta chỉ sau passes,
regression-only không đòi gain/activation riêng.288chỉ workflow. Full5×2×8640
chỉ nếu cả hai qua, đủ ngân sách7200s và còn thời gian audit trước deadline.
Không tự submit/gateway/holdout; notebook chuẩn bị không là evidence.

Nếu đổi upstream sau này: old,old+module,new,new+module cùng điều kiện; tách
hiệu ứng upstream và module. Không có upstream update trong lần kiểm này.

## F. Kiểm phần mềm và sự cố môi trường

Focused suite trên source1aa2ef9:92passed/44subtests/69.48s, JUnit giữ local.
Đây là verification phần mềm, không control gain. Review tĩnh độc lập đọc lại
R18 không tìm material blocking defect; không là run hoặc comfort guarantee.

Lượt pilot01 **FAILED trước mô phỏng**: child import thiếu seaborn, chưa sinh
child receipt; parent báo missing receipt, arms=[]. Wall2.664878891s. Root cause
đọc từ evaluator.log, không gọi đây là candidate regression. Agent đã mở driver
khi kiểm evaluator import chưa hoàn tất; đây là lỗi thứ tự thực thi của phiên.
Raw log/pins/failed summary giữ nguyên, không overwrite. Sau đó hoàn thiện
môi trường, evaluator import đã qua; chưa tự retry. Quyết định cho lượt mới cần
chỉ dẫn người dùng vì protocol no-retries. Không coi passunit là môi trường
simulator đã đủ dependencies.

Thời điểm kiểm đầu20:14giờ Việt Nam, deadline cũ23:59chưa qua; budget full vẫn
không tự đảm bảo thời hạn. Đầu ra kế tiếp phải ghi source/runtime và quyết định
thật; không bịa số hoặc đổi gate. Nếu không chạy được, ghi NOTRUN/inconclusive.

Mọi nghiên cứu/ghi chú mới có Codex hỗ trợ. Không tự nhận giờ công hoặc tác giả
cá nhân A/B/C. Không thêm rawdata/logs/secrets hoặc đường dẫn máy vào Git public.

Auditor của failedpilot01 cũng đã chạy và từ chối `complete pilot required`
(exit1), đúng điều kiện không cấp progression cho run thiếu kết quả. Không có
VERIFIED control audit. Local tracker byteidentical với upstream1fb75606 và
commit phantomoccupants9567419 là ancestor được kiểm lại, không chỉ đọc tài liệu.

### Cập nhật quyền và lần chạy mới

Người dùng đã cho phép đúng một lượt Fairbanks mới sau environmentcheck.
Runtimeworktree sạch được tách riêng từ1aa2ef9 để giữ sourceSHA công khai
không phụ thuộc các commitdocs mới. Giữ600s/arm,1200total,1worker/thread,
no furtherretries. Kết quả được ghi riêng khi hoàn tất, không sửa failedpilot01.

Notion đã kết nối; fetch đúng trang bàn giao bằng ID và URL đều báo
object_not_found với workspace của kết nối hiện tại. Browser đọc được bản
public nhưng không có quyền sửa. Chờ quyền đúngtrang; không tạo root khác.
