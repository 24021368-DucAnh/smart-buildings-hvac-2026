# Tiến triển sau discussion: M29 realization và directional innovation buffers — 11/12/2026

Bản này thay các khuyến nghị R18-first và yêu cầu cung cấp raw10arms trong báo cáo tiếp quản trước. Người dùng xác nhận raw R04/R15 cũ sẽ không có; nghiên cứu tiếp không phụ thuộc tài liệu đó. Không coi kết quả cũ của R15 là đã audit lại.

## Những gì đã xác minh thêm

- M29 do người dùng xuất: ordered executable cells khớp bản local, controlSHA `169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6`. Stored output chỉ bao phủ gateway Atlanta_2,8641steps,totalreward-23.299549913372175. Không chứng minh fullDEV, leaderboard hoặc deployed simulator SHA; xem M29_UPLOADED_BINDING_20261211.json.
- Nmindui publicAPI vẫn V2,30489ký tự controller, SHA `43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b`; chưa tìm thấy publicupdate mới. Không có upstreamupgrade để nhận gain.
- R18 Fairbanks2016 không rearm/additionalrelease, hai rewardCSV byteidentical. Đi đến nguồn occupancy cho thấy arrivalwindow và departurewindow không chồng nhau; delayedreturn-afterdeparture không xảy ra dưới source/config đang pin và zero guards. Dừng R18; không tiếp tục Atlanta/full. Không suy rộng cho gateway source chưa xác minh.
- Nhóm có giai đoạn tự xây trước nmindui: A zonecontroller62b0dde, reheat e3dc6fc, PI56d2329, prestart e2c9ae5; B Ridge/data/evaluation429e234; tích hợp nminduiR01 sau đó3ed9a1a và flow-preservingR04375cc6d. Lịch sử này không biến mọi module cũ thành executable hiện tại, không suy giờ công hoặc tác giả cá nhân từ Git.

## Discussion/source đã đọc và điều nó thay đổi trong thiết kế

Đã đọc trực tiếp bài/bình luận recent-comments, most-votes,765147,759041,759104,759140,762743,758733,761628,760185; cả các nested replies và bài749531/752678. Không chỉ dùng tiêu đề/advertisedscore. Bảng dưới phân biệt nguồn và khả năng chuyển giao.

| Nguồn/version | Họ thực sự làm gì và cơ chế lợi ích | Inputs/compute và repo đã có | Khoảng thiếu thực sự, quyết định |
|---|---|---|---|
| [Online identification765147](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/765147), [arXiv2611.33656v1](https://arxiv.org/html/2611.33656v1) | FullHTML method/appendix:6-coefficientRLS, slowthermalmass, bias, knownobservationlag, two-stepheatinterval/globalprior; code chưa công khai ở thời điểm đọc. Kết quả paper tự báo, có kết quả âm BOPTEST | Temperatures/actions/history, greyboxparams, bounded search. Nmindui đã có gain/load/mass learning và delay replay; thêm RLS chung chung sẽ làm trùng | Cần kiểm realized forecast qua đúng horizon và actualaction trước khi đổi learner. Không triển khai lại paper hoặc nhận advertised gain |
| [Supervisory759041](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759041), [source e960fa3](https://github.com/AsteriosPanoras/supervisory-layer-hvac/tree/e960fa387f2275c30ee3bb1e41e223aa937e9943) | Source OfficialK07Policy học recoverytau từ1hgap và dùng tau*log(D/Dstar), trim/respond supervisory requests. Tác giả phân biệt code paper với controller riêng0.00944 và localgain không luôn chuyểnLB | Clock/temperature/action history; không cần futureoracle. Repo đã có learnedlead_scale, R04pressuretrim, nhiều prestart/waterreset thử âm | Không dùng0.00944 làm dự báo cho codepaper/nhóm. Không ưu tiên thêm một supervisor ghép nhiều module |
| [Stop heating759104](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759104), [source197f249](https://github.com/MorS1337/sb26-stop-heating/tree/197f2493f8dd8a78712036af203cf570d9fbb5c0) | CtrlX/_band/_lead_band/_learn giảm heat khi empty, xét readiness/frost/thermalstate. Cả kết quả âm và shipped/correctedsimulator quan trọng | Có count/clock/temps, nhưng per-zone occupancy và futurearrivals không quan sát. Repo đã có empty-confirm/recovery/R15 | Recovery-limited deeper vacancy bị chặn: participantmetadata không có occupancywindows; zonemaxcoil không bound sharedAHU/pump recovery. Replay tìm0conservative vacancy-onlyAHU-coast opportunities; không viết override no-op |
| [Zonal759140](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759140), [source8b0199b](https://github.com/abdullahcengil/training-free-hvac-sb26/tree/8b0199b7d740f0bf8d9f96523c62676c12d8eef7), frozen/zonal_v16f.py | _identify_m2, _risk_margins, _recovery_hours: online zoneidentification và bảo vệ theo uncertainty/recovery; đọc source, không reproduce kết quả tác giả | Sensor/model/history tương tự nhưng state/assumptions khác. Repo riêng forecast_margin.py/startup_margin.py đã có signed issued-forecast quantiles | Nhánh codex/r09-empty-confirm: Team3ForecastMarginPolicy tại85a7433735972e4c6e5ff0be250314843c3f9583 và Team3StartupMarginPolicy tại3c08827017d81a00fd515ea88ad5baba689ac33b đã fulltest nhưng fail gates. Asymmetry không mới toàn cục hay với nhóm. Hướng mới phải tách uncertainty signal và có simple-shrink ablation; không transplant controller |
| [elreyleonV10](https://www.kaggle.com/code/elreyleon/alifeofavibecoder?scriptVersionId=379305987), [VietV3](https://www.kaggle.com/code/vietnguyen1004/smart-buildings-cpu-b-occupancy-explained?scriptVersionId=379310412) | Đọc cellsource: outdoorEMA24h/hysteresis/leadchanges; FineSearch41+1targets/6mixes và GatedRelease boostedtrees | Outdoorhistory/compute, hoặc trainedgate weights/schema. Returnairconsistency đã cóR03, adaptiveemptyconfirm nhánhđồngđội, breakpointmix đã cóR12 | License mới chưa audit đủ để transplant; densegrid/weatherconstants không là đóng góp mới. Chưa có activeconstraint witness đủ mạnh để ưu tiên localrefinement |
| Reward762743, holiday758733, version761628/760185 | Phải tách physicalcontrol khỏi accounting và deployment; occupancyseedreplay bị host cấm, finalseed có thể khác | Currenttracker đã chứa phantomoccupantsfix9567419 và khớp officialHEAD1fb75606 lần kiểm này; gatewaySHA chưa biết | Không đổ mọi DEV/LB mismatch cho bug; không chọn accounting exploit hoặc sửa simulator/reward trong đối chứng |

Ba repository paper trên kiểm license riêng là Apache-2.0; không suy license của notebook khác. Source paper/abstract, tác giả tự báo, và nhóm reproduce là các mức khác nhau.

SciSpace đã trích methods/requirements/limits thay vì chỉ abstract: [scenario-based HVAC MPC](https://scispace.com/papers/a-scenario-based-predictive-control-approach-to-building-4q62gwkm1x) dùng jointforecast-error scenarios/copula, không chứng minh sign-splitEWMA là calibratedchanceconstraint. [ConnectedthermostatEMPC](https://scispace.com/papers/formulation-and-application-of-an-economic-model-predictive-2ibku1ifo2) cần modelidentification2dayPRBS/weatherforecast/loadproxy; [error-triggeredidentification](https://scispace.com/papers/fault-tolerant-economic-model-predictive-control-using-error-vbze0vsuuk) chỉ extract được bằng chứng hạn chế, chưa đủ chuyển giao. Những paper này chưa được nhóm reproduce. Không nhận guarantee từ tài liệu không triển khai.

## Chẩn đoán mới thay cho chờ raw R15

Sourcec5fc7fc7d54d3afcdcf9efc73e3487030725635c, Denver2016,600sbudget,1worker/thread,no retries. Một R15 instance nguyên bản kiểm mọi action của instance diagnostic trên cùng observation; không sửa parent numericalsource.

| Đại lượng | Kết quả |
|---|---:|
| Actualactions kiểm byteexact |2016/2016|
| Guards/diagnosticerrors |0/0|
| Selectedpulses |10|
| ActualnextOFF / actualnextON |8/2|
| Validcoast errors |80zonevalues thuộc8events|
| Actual-minus-coastprediction mean/min/max | -0.0304649 / -0.188255 / +0.077584K|
| Childwall/CPU |221.539 /221.380s|
| Whole diagnosticwall |224.293s|

Các zonevalues cùng event tương quan; không gọi80samples độc lập, calibratedtail hoặc hiệu quả vật lý đã chứng minh. Hai nextON không phải bằng chứng cần ép commitOFF: parent đã chọnOFF khi observedfloating an toàn. Forecast/targets/load/gain đã đổi; nextONtemperature không label được counterfactualOFF. Không triển khai commitment.

Replay recordedobservations giữ toàn bộ2016actions byteexact và không mô phỏng mới: active-heating zone samples có mediancold/warmEWMAshare≈0.33584/0.66416. Đây là gợi ý rằng absoluteinnovation có thể đặt quá nhiều coldreserve; không phải gain và có thể sai ở Fairbanks/climatekhác. Hạ buffer cũng có thể làm tăng coldloss/rebound.

## Ba hướng có cơ sở và thứ tự

| Ưu tiên | Hướng | Tác động, khác biệt, khả thi | Rủi ro và cách bác bỏ |
|---|---|---|---|
|1 — thử trước, hiệu quả còn chưa biết|Directional learner-innovation buffer trên R04; đối chứng half-noise|Tác động occupied heatdemand; inputs sẵn có/O(Z), module nhỏ. Thay uncertainty signal, không đổi classifier/model/plant; không nhận asymmetry là mới|Comfort/rebound và shrinkageconfounding; ba arm2016 trước full. Chỉ có ý nghĩa riêng nếu hơn half-noise theo gate |
|2 — dự phòng nghiên cứu, chưa đủ dữ liệu để code control|Calibration theo horizon của pulse/coast issuedforecast|10pulses cho thấy measurable realizedpredictionerror; khác learnerinnovation và R08 ordinaryone-stepquantiles. Inputs hợp lệ/history sẵn; thêm delayedforecastqueue O(Z)|Chỉ8OFFevents chưa đủ; ONoutcomes bị censor, forecastpopulation phụ thuộcpolicy. Cần shadowforecast và fixedreservecontrol trước can thiệp. Không tăng reserve hoặc épOFF bằng2coefficients từ8events |
|3 — cần giải quyết assumption trước|Recovery-limited vacancy under sharedplant|Gas/emptyheat là đòn bẩy tiềm năng lớn hơn margin nhưng releasecounts không bằng avoidablewatts|Thiếu validoccupancyhorizon và conservativerecoverybound. ĐangBLOCKED; không mở run để tìm constants |

## Thiết kế hướng chính và đóng góp có thể nhận

Trong `_observe`, sau đúng một parentupdate lấy savedinnovation e (K):

`c_next=.95*c+.05*min(max(-e,0),1)`;
`h_next=.95*h+.05*min(max(e,0),1)`.

Reset c=h=noise/2; validhistory c+h=parentnoise. Sau48validtransitions và ngoài1hstartup, chỉ ordinaryoccupiedbands: heatmargin=clip(BASE+2.5*c), coolmargin=clip(BASE+2.5*h). BASE.06/MAX.5 kế thừa. Half-noise dùng parentnoise/2 ở hai mép; off delegates trực tiếp R04. Invalidcurrent/previousrawtemperature reset support/history từngzone, không học từ giá trị parent đã sửa. Released/prestart/idlebands giữ nguyên.

Đây là heuristicEWMA, không quantile hoặc comfortguarantee. Support/startupguard kế thừa ý tưởngR08/R10, không claimnovelty. Precliptotalbudget của directional vàhalf bằng nhau; clipping có thể phá equality, phải log capfrequency/actualmargins.

Files: directional_buffer.py, directional_buffer_pilot.py, hai focusedtests; nmindui_original.py/policy.py/officialevaluator/reward không sửa. pressure_trim.py thuộc parent nhánhR15 có helperextraction `_trim_selected_plan` khác handoffR18SHA nhưng cùng R04math; không relabelhash. Pilot actualR04rewardCSV khớp byte baselineR18cũ.

Công nhóm có thể nhận: câu hỏi residualsignal, thiết kế/implementation smallmodule, flagoff/reset/signedsupporthandling, half-noiseablation và source-bound evidence. Inherited: toàn bộ nmindui vàR04, signeduncertaintypriorart, startupguard. Không nhận gain toàncontroller, không giả giờ công/tác giảcánhân; code/research/checks có Codex hỗ trợ.

## Predeclared gates và trạng thái thực nghiệm

Fairbanks2016×3,600s/arm,1800s total,1worker/thread,no repeatedarms; source/inputpins vàzero guards. DirectionalvsR04gain≥0.1%, deltaloss≤1e-7, deltaweightedcomfort≤1e-6, target+actuatordifferences. Riêngdirectional đónggóp: half làmfailR04comfortgate trong khi directionalpass, HOẶC directionalbetterhalfloss>1e-7 mà comfort≤half+1e-6; phải cótarget+actiondifferencevs half. Nếu fail dừng, không Atlanta/full hoặc hạgate.

Sourcefreeze public `456d49a275be032c892759f133481032c0eb3d3a`, tree80ae9aee92b687edf77c95cb5ce15c767a838a54.73focusedtests pass1.84s sau2reviewfixes (finite summarytotal/commonobjectiveweights). Review module vàrunner độc lập trước launch, không là independentreproduction.

Pilot R04 hoàn tất2016/0guards116.018s; originalorchestrator ghiFAILED ở kiểm rewarddecomposition quáchặt1e-10. Maxroundoff1.1920929e-8 do proto float32fields independentrounding. Giữ nguyên failedreceipt/source/raw; không chạy lại R04. Externalcontinuation chỉ thực thi hai arm chưa chạy, mỗiarm mộtlần/cùng frozenchild, không sửa sourcepins hayperformancegates, conservativeoriginal1800sdeadline. Auditor dùng bound2*eps32*(sumabsweightedcomponents+absreward)+1e-15 từ kiểu dữ liệu. Phải công khai cả originalFAILED vàcontinuation, không gọi run liền mạch khôngsựcố.

### Kết quả đã audit độc lập: STOP_NO_PROMOTION

| Arm | Mean loss | Weighted comfort | Weighted cost | Weighted carbon |
|---|---:|---:|---:|---:|
| R04 |0.03822765338842028|0.0000137261917665281|0.0107871637841425|0.0274267633716446|
| Half-noise |0.03814690811167752|0.0000148660719380205|0.0107587144139163|0.0273733276165951|
| Directional |0.03824828322981445|0.0000127961728518735|0.0107895297058305|0.0274459572945200|

Directional loss **tăng0.053965754%**, delta+2.0629841394e-5; comfort cải thiện9.3001891465e-7, nhưng không bù cost/carbon tăng. Target/action khác R04 tại672/674steps, kháchalf675/679steps: module có hoạt động, không phải no-op. Half-noise giảm loss0.211222164%, nhưng comfortdelta+1.1398801715e-6 vượt gate1e-6, nên cũng dừng. Không chọn nhánh chỉ theo meanloss hoặc hạgate sát kết quả.

Cả3arm2016steps, finiteCSV/actions,0guards, cùng timestamps/occupancy/weights. Independent audit khớp source456d49a, original/stagedinputpins, original/continuationfilehashes và mọi số/gate. Childwall116.018/109.340/111.129s; CPU115.838/109.186/110.987s. Conservativeoriginalelapsed447.979s<1800s. OriginalFAILED vẫn giữ; không có arm nào chạy lại.

DIB meanheat/coolbuffer0.078657/0.071491K; half0.075221/0.075221K. Dấu tương đối ở Fairbanks ngược gợi ý warm-dominant Denver. R04 có42capedges, hai nhánh0; trajectoryfeedback cũng làm classifierstate/releasedzonesteps khác nhau dù codeclassifier không đổi. Không quy số gain/loss thành pure signallocation hoặc suy causalplantenergy từ proxy. Đây là phản chứng cho việc chuyển một tín hiệu residual từ Denver sang thiết kế buffer chung.

**Không mở Atlanta/full, khôngpromote, khôngtuning thêm.** R04 vẫnselected. DIB_M35 chỉ là notebook competition experimental lưu để review, PREPARED_NOT_KAGGLE_VERIFIED/STOP_NO_PROMOTION, không được quảng cáo hoặc khuyến nghị nộp như bản tốt hơn.77focusedsoftwarechecks pass2.67s, gồm sourcehash và embeddedadapter parity/reset; không là actualgateway.


Không tựsubmit/holdout/merge. Notion cùng hồsơB đã thử connector đúng haiID/URL nhưng object_not_found; publicbrowser không có quyềnedit. Không tạo rootmới, không chờ người dùng cấp thêm tài liệu. Báocáo này có thể dùng để cập nhật cùng hồsơ khi quyền khảdụng.

## Kiểm tra thêm hướng dự phòng bằng history, không mở mô phỏng

Replay lại toàn bộ2016observations/actions của M29, không gọi env.step; actions byteexact/zero guards. Ghi forecast của mọi group thay vì chỉ selectedpulse:11791actualOFFcoasts,111365zonevalues, nhưng phần lớn nằm ngoài tình huống định dùngpulse. Trong44occupiedfirstONcoasts, áp điều kiện lịch ổn định/eligibility hiện có chỉ còn8events/80zonevalues, có cùng số lượng và các thống kê với8selectedpulse đã biết; summary không chứa eventIDs để chứng minh hai tập đồng nhất. Vì vậy không được dùng số11791 để quảng cáo sample support cho pulsecalibration. Pool gộp không đúng population eligible; chưa phân rã hết từng nguyên nhân sai số, nên không dùng làm lý do thêm correctionconstant.

Dự phòng vẫn đáng nghiên cứu ở mức forecast theo horizon/regime, nhưng **chưa đủ cơ sở triển khai gate/calibrator mới** từ trace này. Muốn tiến tiếp phải thu shadowforecast với source/inputs/actualnextOFF hợp lệ trên các runs được thiết kế riêng; ONoutcomes không thể biến thành OFFlabels. Không cần người dùng cung cấp file hoặc rawR15 cũ. Không mở diagnosticfull hay chỉnh controller để tận dụng thời gian còn lại trong lượt này.

Prototype offline đầu tiên dùng nhầm attributegroups, bị actionidentitycheck chặn và không tạo kết luận; sửa sang members rồi kiểm lại2016steps. Đây là sửa công cụ replay, không chạy lại arm mô phỏng hoặc thay gate. Source và log cả lần lỗi được giữ cùng raw evidence.

ActualM29diagnosticsourcec5fc7fc là localcommit; mọi file trong inventory runtime đã so bytehash và có tại public456d49a. Đây là per-file sourceequivalence, không thay sourceSHA trong receipt và không nhận Gitcommit/tree giống nhau. Phân biệt này cho phép kiểm lại mà không mất provenance.

Clean checkout từ snapshot đã commit:13focusednewchecks pass1.18s, không có artifacts/generatedworkspace data và gitstatus sạch. Đây là kiểm portablepackaging/source, không chạy mô phỏng mới.
