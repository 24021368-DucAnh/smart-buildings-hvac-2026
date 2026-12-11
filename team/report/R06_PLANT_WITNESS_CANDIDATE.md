# Ứng viên witness: R06 giảm proxy nhưng pump pressure tăng

**Cập nhật 11/12/2026:** user đã chạy verifier và receipt xác nhận `FOUND_DISPATCHER_LEVEL` (reference row 2 → selected row 44, đủ 360 row, component guard qua, pump formula 8.96697 → 9.03929). [Bằng chứng và diễn giải](R06_AFTER_WITNESS.md). Phần NOT RUN bên dưới là lịch sử trước lượt user chạy; unit suite witness vẫn NOT RUN. Phạm vi vẫn là dispatcher inputs nhân tạo, không phải episode/boost/score đã kiểm chứng. Controller giữ nguyên.

11/12/2026. Status: ANALYTIC_CANDIDATE_NOT_SOURCE_EXECUTED. Đã dựng state và tính đại số;chưa chạy actualverifier/test bởi agent. Không benchmark/simulator/training/inference mới. Controller/payload c5cdc33 giữ nguyên.

## Điều đã có và điều chưa có
Ứng viên có inputs chung cho source _dispatch R04/R06 vàgiữ đủ360row grid gốc. Khác ví dụplant-only trước,coil/conductance/supply ởđây suyra từ nhánh nhiệt cùngstate,không tự gán componentarrays tùyý. Tuy nhiên sourcefullargmin,so sánhmiss chínhxác ởfloatingpoint vàbindingR04row phải được user chạy verifier. Chưa công bố FOUND trước bướcđó.

Cấp độ tìm kiếm là SYNTHETIC_DISPATCHER_INPUTS_NOT_EPISODE_REACHABILITY. Verifier injectfields bằng __new__ vàgọi protected _dispatch;không replayconstructor,_targets,_observe hoặcget_action. Band rộng vàload lớn là inputs stresscase,không chứngminh nằm trong các config/episode thực tế. Gain/area/coupling hợp lệ theo bounds native không chứngminh observerhistory cóthể sinh đúng state.

## 1. Dựng trường hợp
Một AHU,11zone:zone0 cầnreheat;10zone còn lại cầnlàm mát.

- g0=832.5W/K,không phải flow m³/s. AIR_WK=1207.2.
- Cùngratedflow cho11zone: qmax=g0/(1207.2×0.1×sqrt(200/2000)),khoảng21.8m³/s. Nó làm minimumconductance ở200Pa bằngg0 vàfullconductance bằng10g0.
- low=293K,high=305.25K,cùng các row. Water=330K,area1000m²,coupling8000,gain=1/8192 nằm trong[0.35,3]×gain0.
- temp/mass zone0=285K;10hotzones=306K. last_flow=(7.4,0.1,...,0.1) làm weightedreturn287.5K.
- outside=1705/6K. Mixedair khi r=.25 là285K,khi r=.5 là285.833333K,khi r=.7 là286.5K.
- Chọn load để need_low củazone0=12g0=9990W và need_high của mỗihotzone=−20.25×10g0=−168581.25W. Verifier tính load từ cùng gain/temp/mass/coupling,công thứcsource;không sửa equations.

GridPRESSURES9giátrị,SETPOINTS10giátrị,RECIRCULATIONS4giátrị giữnguyên. Vì mọi mixedtemperature<=286.5 vàSETPOINTS tối thiểu285,chỉ có6nhóm actualsupply/recirc khácnhau. Các setting SATlớn cóthể trùng actualsupply do min(setpoint,mixed).

## 2. Hai row dự kiến

| Đại lượng toán học | Reference native | Candidate R06 dự kiến |
| --- | ---: | ---: |
| Pressure native |200|260|
| Recirculation |0.25|0.70|
| Actualsupply dựđoán |285|286.5|
| Conductance coldzone |g0|sqrt(1.3)g0|
| Conductance mỗihotzone |10g0|10.8g0|
| Coldcoil |16650|16159.7742691|
| Hotcoil |0|0|
| Miss toán học mọizone |0|0|
| Chiller toán học |0|0|
| Fan trước trim |27086.4396952|28265.9674011|
| Fan sau trim |27086.4396952|25361.0956744|
| Native score |68114.2354208|69865.1123312|
| Posttrim score |68114.2354208|64345.8560504|
| Pumppressure theo công thức |8.9669675857|9.0392878768|

Bảng là tínhđại số,stdmath từ inputs đã dựng,không là output source _dispatch hoặc physicalmeter. Score proxy không là tiền/kWh/officialreward.

Nguồn cơ chế:floorflowcoldzone tăng theo sqrt(P),supply tăng1.5K làmcoil giảm,nhưngdenominatorwater−supply giảm45→43.5K. Coil giảm khoảng2.94%,denominator giảm3.33%,nênwant=coil/(COIL_WK×lift) tăng. Ngưỡng9 bịvượt trong côngthức. Actualboost_until chỉ cậpnhật nếuwater_slot có vàfull_decide đi qua nhánhđó;verifier chỉ gọiđây là new_boost_threshold_crossing.

## 3. Vì sao không chỉ so hai row tự chọn?
Reference phải lànativeargmin thật,R06 phải chọncandidate thật sau guard. Dự kiến native ởP200/r.25;P200/r.5 vàr.7 với mixedwarmer thiếucoolingcapacity,chịu misspenalty lớn. P260/r.5 đủcooling nhưngcoldcoil tăng,không quaR06guard. P260/r.7 đủcooling vàcoldcoil giảm;posttrimfan giảm. P>=340 với cùngactualsupply tăngfloorcoldflow vàcoil;không tạo row tốt hơn trong nhánh đã đủcapacity. Các row làm lạnh dưới mixed cóchiller>0 thay vì0.

R06_PLANT_WITNESS_ANALYTIC.json lưu12closed-formcases P200/P260 cho6nhómactualsupply/recirc. Lập luậnmonotonicP còn phải đối chiếu với toàn bộsourcegrid thực vàfloatguard. Không xem bảng12case là xácnhận đã chạy360row;không tựbỏrow khỏi dispatcher.

## 4. Verifier user chạy
Tool mới team_tools/verify_r06_plant_witness.py chỉđược chạy thủcông theo AGENTS. Nó:
1. Kiểm5policyfiles khớp canonicalSHA từsourceZIPfrozen.
2. Inject cùngstate vàoactual R04 vàR06,giữđủ360row.
3. Tracer gọi nguyên super()._rank_candidates,không lọc/clip/ép winner;chỉ copyarrays sauchọn.
4. Bindnativeargmin của tracer vềplanR04 thực vàkiểmcomponentguard từngzone với so sánh<= chínhxác.
5. Tính pump theo sourceformulatranscription từ actualreturnedcoil/supply,cùngwater. Không gọifull_decide hoặcplantmeter.
6. Ghi witness.json vàgrid_rows.json trongoutputmới. FOUND_DISPATCHER_LEVEL chỉkhi đổirowthật,guardđạt,pumptăngvàcross9. Nếu không,ghi NOT_CONFIRMED,exit2;không sửaguard đểtạo witness.

```powershell
& $py -B -m team_tools.verify_r06_plant_witness --output artifacts/r06-plant-witness-01
```

Không simulator/episode/Kaggle,không train. Đây vẫn làruntime controller-method verification nên user chạy,agentchưa chạy theoquyước. NumPyversion ghi trongreceipt;exactfloatoutcome chỉ áp dụngruntime đó. Nếu khácpinKaggle2.0.2 thìkhông tự suy bit-identical vớiKaggle.

Tuỳ chọn unitfile tests/test_r06_plant_witness.py hiện NOT RUN. Không dùng skip/xfail đểche candidatekhôngđạt. Test cóthể bác ứngviên,nó không tựchứngminh controller sai.

## 5. Cách diễn giải sau khi chạy
FOUND_DISPATCHER_LEVEL là phảnví dụ ởlớp dispatcher với inputs đã inject,không làrealepisodewitness vàkhông chứngminh scorekém. Muốn nângcấp cần kiểm _targets/metadata/history hoặc realtrace. NOT_CONFIRMED thì đọcselectedrow,miss/chiller/coil vàruntime;ứngviên chưa được xácnhận,không tuyênbố đã tìm.

Ngaycả khi confirmed,caseđược thiết kế gầnthreshold để tìmcounterexample,không đại diện tần suất trongdataset. Chưa đủlýdo thêmguardR07:phải chờfullR06 vàđánhgiáimpact/activation. R04baseline vàpayload hiện tại giữnguyên.
