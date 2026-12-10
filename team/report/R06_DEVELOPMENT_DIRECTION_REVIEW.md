# Hướng phát triển HVAC: đánh giá bằng chứng và mức mới

Ngày 10/12/2026. Kết luận: trục phát triển đã rõ ở mức câu hỏi nghiên cứu, chưa đủ bằng chứng khóa thuật toán tiếp theo. Giữ R04 làm baseline, đợi R06 full; nghiên cứu khoảng cách proxy–reward và phối hợp AHU với plant. Controller/payload đang chạy không sửa. Đây là phân tích source/literature và tính lại export cũ, không có benchmark/training mới.

## 1. Cách nhóm đang làm có ổn không?
Có cơ sở: nhóm đã xây base A/B và hạ tầng trên starter kit trước khi tích hợp controller nmindui; sau đó giữ baseline, phát triển các biến thể nhỏ, khai báo gate, chạy paired comparison, audit và giữ kết quả âm. Những bước đó tạo đóng góp kỹ thuật/thực nghiệm có thể truy vết. Không cần bỏ mã kế thừa để có đóng góp thật; cần chỉ rõ phần nào kế thừa, phần nào nhóm thay và bằng chứng thay đổi đó có ích.

Điểm còn yếu là gain nhỏ và tập đã xem ít, proxy chưa đại diện hết hệ thống, và cơ chế dẫn đến score thay đổi chưa được đo trực tiếp. Unit/audit tooling đáng làm nhưng không tự trở thành đóng góp thuật toán hoặc tăng điểm. Cần chuyển từ 'tạo thêm phiên bản' sang 'giải một cơ chế sai lệch cụ thể rồi làm ablation'.

Đánh giá này không hứa điểm học phần hoặc thứ hạng. Code/tài liệu/analysis có Codex hỗ trợ; đóng góp cá nhân và human-hours phải theo log thực tế, không suy từ commit.

## 2. Có mới không? Nói đến mức nào là đúng?

| Phần | Đánh giá hiện tại | Cách nói có thể bảo vệ |
| --- | --- | --- |
| Tích hợp notebook/controller nmindui | Tích hợp và tái lập; chưa là thuật toán mới | Nhóm tạo baseline tham chiếu, wrapper/hợp đồng reset và hạ tầng kiểm chứng |
| R04 pressure trim | Nguyên lý pressure reset/damper critical zone đã có prior art | Nhóm thích nghi vào native flow law, xét mọi zone, kiểm encoded action và đo paired result |
| R05 post-trim fan repricing | Biến thể mục tiêu cục bộ, đã có kết quả âm | Nhóm kiểm giả thuyết sửa cost trước chọn row; báo kết quả không vượt baseline |
| R06 componentwise guard | Ứng dụng tiêu chí dominance/quay về baseline; chưa chứng minh novelty quốc tế | Nhóm thiết kế filter trên các proxy có sẵn, nêu giới hạn same-state và đo hiệu quả thực |
| ZIP audit/report/provenance | Đóng góp engineering/reproducibility | Bảo đảm quyết định bám raw evidence, không gọi số tests là gain |
| Hướng AHU–plant tiếp theo | Câu hỏi nghiên cứu cụ thể, chưa triển khai/đo | Kiểm tác động composition và hysteresis trước khi đề xuất candidate mới |

Pressure reset theo damper và Trim & Respond đã được nghiên cứu trước đó: [Walaszczyk & Cichoń,2017](https://scispace.com/papers/impact-of-the-duct-static-pressure-reset-control-strategy-on-qw0aefof0q?utm_source=chatgpt&utm_medium=tool). Vì thế không gọi 'giảm áp suất theo damper' là sáng kiến mới toàn cầu. Ràng buộc flow mọi zone có giá trị triển khai trong dự án, nhưng closed-form từ luật căn bậc hai cũng không đủ để khẳng định theorem mới.

Không tìm thấy một bài trùng tên/công thức trong một lượt search không chứng minh độc nhất. Đã tìm4nhóm câu hỏi qua SciSpace, đọc abstracts và trích xuất4paper liên quan; chưa review toàn bộ PDF hoặc systematic literature review. Bảng này đánh giá mức claim được bằng chứng hiện có hỗ trợ, không cấp chứng nhận novelty.

## 3. Data kiểm lại kết quả: cải thiện có tập trung ở một ca không?
Nguồn điều khiển số liệu là hai audit/report VERIFIED riêng: R04_VERIFIED_RESULTS.json và r05_verified_20261210/R05_RESULTS.json. Script analysis_r06_direction.py chỉ đọc hai export này, xác nhận5ca/metric/delta/mean và lưu input SHA256; không gộp hai trial khác snapshot. Công thức loss=abs(total_reward/8640), suite mean=trung bình đều5case, positive relative reduction là candidate tốt hơn.

| Trial | Gain full5case | Tỷ trọng gain/net deterioration từ Fairbanks | Gain trên4case nếu bỏ Fairbanks |
| --- | ---: | ---: | ---: |
| R04 so R01 | +0.1213676536% | 92.2016% tổng gain | +0.0376450449% |
| R05 so R04 | −0.0054196016% | 134.0439% net deterioration | +0.0073323246% |

Đây là sensitivity mô tả hậu nghiệm, KHÔNG thay gate, không là holdout mới và không là lý do loại Fairbanks khỏi nghiệm thu. Tỷ trọng134% không sai: phần xấu đi tại Fairbanks bị các ca khác bù một phần. Trong trialR05, Fairbanks đóng khoảng74.84% tổng baseline loss dù mỗi case có cùng trọng số trong mean; mức loss của case này lớn hơn.

Hệ quả: R04 có gain thật trong protocol đã audit và cả5case giảm loss, nhưng tổng gain khá tập trung. R05 không đơn giản 'hoàn toàn vô dụng', cũng không được chọn riêng case thắng để triển khai. Năm case đồng thời khác building và climate nên không đủ tách effect khí hậu; không hardcode climateID. 8640steps/episode không phải8640thử nghiệm độc lập. Chưa có multiple-seed/independent generalization để khẳng định statistical significance.

R05 weighted comfort tổng giảm0.30486460, nhưng cost tăng0.14016237 và carbon tăng0.19119990. Đây là phân rã số học, không tự xác định một nguyên nhân. Xem R05_RESULTS.md để giữ phạm vi và nguồn raw.

## 4. Cơ chế cụ thể có thể nghiên cứu tiếp: composition AHU–plant
Source nmindui_original.py:417–470 xếp hạng plan từng AHU;544–564 tính pump/valve và hot-water target sau khi các plan đã chọn. Khâu plant dùng:

    lift_z = max(water − supply_z, 1)
    want_z = coil_z / (COIL_WK × lift_z)
    pressure = clip(max_z(want_z)² × 1.03, 0, 20)
    nếu pressure > 9: boost_until = k + 36

R06 ở guarded_rank.py kiểm fan/chiller/coil_z/miss_z so với rowR04 cùng state, chưa có điều kiện riêng cho want_z,shared pressure hoặc boost transition. Điểm cần kiểm: 'coil không tăng' có tự suy ra các đại lượng plant không tăng trên tập row thực sự reachable không? Không được kết luận chỉ vì code chưa ghi điều kiện là chắc chắn có bug.

Minh họa RIÊNG công thức plant: COIL_WK=125.4,coil=12000W,water=330K. Nếu supply290→300K thì pressure tính được5.8950→10.4800, đi qua ngưỡng9. Đây là đầu vào hypothetical vào composition, chưa chứng minh hai row ấy đồng thời khả thi ở dispatcher/cùngstate, và chưa chứng minh R06 guard nhận cả hai. Nó không phải counterexample đầy đủ, không là nguyên nhân đã quan sát của R05/R06 và không cho phép kết luận gas/score sẽ tăng.

Điều mới hữu ích để nhóm làm là tìm witness reachable hoặc chứng minh quan hệ đơn điệu khiến cơ chế này không xảy ra, rồi đối chiếu trace thật. Nếu không có witness thì bác bỏ giả thuyết thay vì vẫn thêm guard. Tình huống reachable cần giữ water,state,grid,maxflow và thermal constraints của cùng decision, không tự dựng component arrays bất nhất.

Tài liệu [Cigler et al.,2013](https://scispace.com/papers/on-the-selection-of-the-most-appropriate-mpc-problem-730q6gt9am?utm_source=chatgpt&utm_medium=tool) hỗ trợ lo ngại rằng formulation/input proxy và model mismatch có thể làm MPC kém controller quy ước; không chứng minh cơ chế cụ thể trên xảy ra trong repo. Nghiên cứu [Salsbury et al.,2023](https://scispace.com/papers/a-general-purpose-real-time-optimization-strategy-applied-to-k0eyyuu9?utm_source=chatgpt&utm_medium=tool) tối ưu supply-air temperature để giảm simultaneous heating/cooling hỗ trợ xem xét fan và thermal/reheat cùng nhau; không được gán cho paper một globalplant controller hoặc safety guarantee mà nguồn chưa thiết lập.

## 5. So sánh hướng phát triển

| Hướng | Cơ sở trong dự án | Cần làm trước | Mức ưu tiên và rủi ro |
| --- | --- | --- | --- |
| Kiểm proxy và composition AHU–plant | R05 component tradeoff; khâu sharedpump/boost nằm sau localranking | Tìm reachable witness/monotonic proof,trace plan và plant tại cùngstate; không đổi inference đang chạy | Ưu tiên nghiên cứu gần nhất. Nếu thêm guard có thể càng no-op; nếu không có witness thì không triển khai |
| Xếp hạng có xét bất định model | Proxy là dự đoán; online model có error | Train-only residual calibration theo regime,coverage,group split; so persistence/model thực tế | Trung hạn. Không gọi confidence bound là bảo đảm khi chưa calibration |
| Phối hợp preheat/occupancy với plant | Nhóm đã có base/preheat; hysteresis và anticipation có thể quan trọng | Baseline timing,forecast error và cold-start; tách tác động zone/plant bằng ablation | Có chiều sâu nhưng scope/rủi ro comfort và tuning lớn; không bật vội sát report |
| Đổi hệ số hoặc nới guard R06 | Có thể tăng activation | Phải có mechanism/evidence và validation riêng | Không ưu tiên tune trên5ca đã xem; không tự đổi0.1%acceptance gate |
| DeepRL/long-horizon MPC mới từ đầu | Literature phong phú nhưng chưa có evidence trong pipeline này | Simulator budget,model/forecast/reward fit,stable training,OOD và ablations | Để sau deadline hiện tại. 'Dùng thuật toán lớn' không tự làm mới hoặc có ích |

Hướng bất định có nguồn tham khảo [Huang et al.,2016](https://scispace.com/papers/reducing-energy-consumption-for-buildings-under-system-4mq10ynl7w?utm_source=chatgpt&utm_medium=tool); robust MPC yêu cầu mô tả uncertainty và có chi phí/bảo thủ. Không gắn nhãn RMPC cho một threshold tùy ý. Trong dự án, Ridge trước đó kém persistence111/120zone của corpus đã xem; không lấy model ấy đưa online chỉ vì muốn có ML.

## 6. Lộ trình có điều kiện sau R06
1. Bây giờ: giữ code/payload; acc thứ hai review proof/reachability/source claims; acc chính ghi literature,phân rã và chuẩn bị audit. Không cần thêm Kaggle chỉ để đọc paper hoặc tính bảng sensitivity.
2. R06 về: audit đủ10arm,từngcase,7gate và activation. Nếu no-op, không mặc định thêm guard chặt hơn. Nếu kém dù guard kích hoạt, ưu tiên mechanism/trace/uncertainty. Nếu tốt và đủgate, xem xét giữ candidate đã kiểm rồi đóng kỹ thuật viết report.
3. Chỉ khi còn thời gian và có mechanism/witness: thiết kế một candidate mới xét AHU–plant,khai báo objective/guard/feature availability trước. Không đọc hiddenreward/config làm feature,không hardcode scenarioID; giữ nguyên baseline và mọi history cũ.
4. Ablation tốt nhất so R04,R06 và candidate mới trong cùng source/environment.15arms×8640 có thể mất nhiều giờ; phải lập budget trước. Nếu budget/deadline không đủ thì không hứa kết luận ba-way từ các trial không cùngsnapshot. Không mở frozenholdout nếu chưa có quyết định nhóm.
5. Tập5case này là development đã dùng để chọn hướng. Muốn claimgeneralization cần additional predeclared scenarios/splits và phép đo độc lập phù hợp; không dùng leave-one-out sensitivity ở bảng trên thay thế.

Mục tiêu thực tế trước report là một câu hỏi rõ,baseline mạnh,một can thiệp có cơ chế,ablation và giải thích cả thành công/thất bại. Không cần biến mọi hypothesis thành candidate hoặc đánh đổi thời gian viết report để có số phiên bản lớn hơn.

## 7. Tên hướng và câu trình bày đề xuất
Có thể gọi hướng: **Điều khiển HVAC dựa trên mô hình vật lý, có ràng buộc tham chiếu baseline và xét phối hợp AHU với plant**.

“Nhóm xây base trên starter kit rồi tích hợp một controller tham chiếu để có baseline mạnh. Nhóm phát triển pressure trim bảo toàn flow,kiểm tác động của việc thay proxy xếp hạng và thiết kế bộ lọc theo thành phần. Từ kết quả đối chứng,nhóm nghiên cứu khi nào tối ưu tại AHU không đại diện chi phí toàn hệ thống. Phần mới của nhóm nằm ở can thiệp cụ thể,phân tích cơ chế và bằng chứng trong bài toán này; không nhận các nguyên lý pressure reset/MPC là phát minh của nhóm.”

Chỉ thêm câu 'phối hợp plant cải thiện' sau khi đã triển khai và đo. Với R06 hiện tại phải nói đang chờ full result. Không dùng “phương pháp hoàn toàn mới”,“đảm bảo tiết kiệm” hoặc“state of the art” từ bằng chứng hiện có.

## Nguồn và khả năng tái kiểm
- Literature:4nhóm SciSpace searches,4paper trọng tâm có methods/limitations/assumptions extraction; không fullPDF review. Bảng nguồn portable đi cùng bản này.
- Evidence: R06_DIRECTION_EVIDENCE.json và analysis_r06_direction.py. Hai input audit/report giữ SHA256; các gain tính riêng từngtrial. Không có mô hình mới/holdout/testsuite/rollout.
- Source: nmindui_original.py:417–470,544–564; guarded_rank.py. Line refs pin theo controller sourcec5cdc33,không đổi.
- Unit counts là USER_REPORTED evidence về software; không là rawcontrolscore. Nhóm cần giữ nguồn nmindui/starterkit,AIassistance và humanlog đúng phạm vi.
