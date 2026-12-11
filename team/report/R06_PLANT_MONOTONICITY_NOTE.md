# Ghi chú độc lập: một điều kiện đủ cho pump pressure không tăng

Ngày11/12/2026. Phân tích toán/source,không là controller mới hoặc kết quảrollout. Sourcepin c5cdc33,nmindui_original.py:544–564. Codex hỗ trợ soạn;không nhận theorem mới hoặc guaranteedreturn.

## Phát biểu có giả thiết rõ
So hai bộ plan global của TẤT CẢ zones sau AHUdispatch nhưng trước composition plant,ở cùng currentstate. Gọi reference0 là các row R04 giả định ở chính state đó,candidate1 là các row xétthay. Giả thiết:
- C1_z,C0_z là coilpower native hữu hạn,không âm;C1_z<=C0_z mọizone.
- S1_z,S0_z là supply dự đoán native hữu hạn;S1_z<=S0_z mọizone.
- Cùng water hữu hạn W,COIL_WK=a>0,cùng thuậttoán clipping vàthreshold. Không thaymodel/observer/plantstate giữa hai phépcomposition.

Đặt L_i,z=max(W−S_i,z,1)>0 vàu_i,z=C_i,z/(a L_i,z). VìS1<=S0 nênL1>=L0. DoC>=0:

```text
u1 = C1/(a L1) <= C0/(a L1) <= C0/(a L0) = u0.
```

Suyra max_z(u1)<=max_z(u0). Các hàm square trên miềnkhôngâm,nhân1.03 vàclip[0,20] đều đơn điệu. Code chỉ dùng pressure đó nếuany(C_z>1),ngược lạipressure=0. Predicate any(C1>1) không thểtrue khi any(C0>1)false vìC1<=C0. Xét hai nhánh này cho kếtluận:

```text
p1 <= p0.
1[p1 > 9] <= 1[p0 > 9].
```

Vậy candidate không tạo một sựkiện boostthreshold mới khireference không tạo ở CÙNG bướccomposition. PumpON trong code do pressure>0 cũng không thể mới bật khireferenceOFF dưới các giảthiết trên. Đây là kếtluận về côngthức native,same-state;không là energy/carbon/comfort hay return guarantee.

## Những điều chưa được chứng minh
- Đây là điều kiện ĐỦ,không cầnthiết. Supply tăng chưa đồng nghĩapressure tăng;coil cóthểgiảm đủ đểbù denominator.
- Chưa chứng minh R06 hiện tại tựsuyra S1<=S0 từ các điều kiện khác hoặc actualgrid reachablewitness. R06 chỉ explicitguardfan/chiller/coil/miss. Việc thiếu explicitguard không tự làbug.
- S là dựđoán trongplan,không làsensoractual sauclip/delay;W vàstate tươnglai cóthểkhác sauaction. Không suy pump điện thật,gas hoặc entiretrajectory không tăng.
- Mỗi quyếtđịnh AHU chỉ so với cùngstate củaR06;không được so với hiddenstate của một R04 rollout độc lập. Điều kiện phải xét toàn bộplanvector chung,không tốiưu riêng mộtcoil rồi bỏ qua AHU khác.
- Không chứng minh BOOSTduration,water futuretarget hoặc mộtcumulative metric có thứtự trên các rollout khácnhau. Không gọi đây làsafetyfilter theorem.

## Dùng kếtluận để thu hẹp researchquestion
Accreview thứhai ưu tiên những row R06 có ít nhất mộtS1_z>S0_z nếu muốn tìmpressure-regression witness;miềnS1<=S0 đã có sufficientbound ở trên. Candidatewitness phải sinh được từ cùnggrid/state/thermalconstraints vàqua toàn bộR06guard,không dựngcomponentarrays độc lập. Nếu tìmđược thì đo p/boost và sau đó mới xemmeter/score;không tự kếtluận causalregression từmột proxy.

Không thêm S<=S0 vào controller ngay:guard thêm cóthể chặn phươngán tốt vàlàmno-op. Cần realR06result và phân tíchfeasibility trước. Ví dụcomposition-only12000W,W330,S290→300 ở reporttrước vẫn chỉ là minh họa,vì chưa chứngminh reachable/guardaccepted.

## Công việc song song
A/reviewer: kiểm phép suy luận/giảthiết, tìm proof rộng hơn hoặc reachablewitness ởmiềnS tăng. B: giữmetric/provenance,sẵn sàngaudit outputthật. C: chuẩn bịrecord scoreversion/controlhash vàreport,frozencontroller giữnguyên. Không cần chạybenchmark,testsuite,fitmodel hoặc dùngthêmquota đểđọc/tínhghi chú này.

## Làm rõ nhãn boost

1[p>9] là indicator vượtngưỡng. Code chỉ cậpnhậtboost_until trongnhánh cówater_slot. Lemma pressure/indicator không tự xácnhận một actualboostevent hoặc toàn bộhistory. Verifier mới ghi new_boost_threshold_crossing,khôngghi boostđãthựcthi.
