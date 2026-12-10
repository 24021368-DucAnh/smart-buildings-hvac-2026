# R06 — từ kết quả âm R05 đến bộ lọc cải tiến quanh R04

Ngày10/12/2026. Status: IMPLEMENTED_CANDIDATE / UNIT TESTS NOT RUN / KAGGLE NOT RUN. Baseline vẫn R04. Nghiên cứu và code có Codex hỗ trợ; đóng góp cá nhân/human-hours cần log thật của nhóm.

## 1. Câu hỏi nghiên cứu và bằng chứng hiện có
Có thể giảm fan proxy mà tránh những đánh đổi bất lợi sang chiller, reheat và comfort ở mức phương án không? R05 đã audit VERIFIED, KEEP_R04. Mean R04=0.011317605897921718, R05=0.011318219267071088; loss tăng0.0054196016%.

| Ca | Delta loss R05−R04 | Chiều kết quả | Số thay row |
| --- | ---: | --- | ---: |
| Fairbanks | +4.110920778e-6 | Kém, vượt gate | 827 |
| Denver | +4.890254449e-7 | Kém, vượt gate | 442 |
| Phoenix | −3.187783545e-7 | Tốt hơn | 420 |
| Atlanta | −1.221544561e-6 | Tốt hơn | 255 |
| Singapore | +7.222438904e-9 | Gần bằng, trong tolerance | 4 |

Tổng weighted comfort giảm0.30486460; weighted cost tăng0.14016237, carbon tăng0.19119990. Meter electricity cost tăng2.71509706, gas cost tăng2.16233231, tổng cost tăng4.87742937, carbon tăng13.99238529 theo đơn vị report gốc. Không tự gán đơn vị tiền/khối lượng khác. Proxy saved fan của mỗi policy dùng phương án chưa trim của chính policy làm mốc; không so trực tiếp các số đó như net energy saving giữa R04/R05.

Cơ chế khả dĩ: fan repricing đổi row; row mới cũng đổi supply, recirculation và coil, rồi online identification/occupancy và trạng thái tương lai thay đổi. Controller dùng ELECTRIC_WEIGHT=1.9 và COMFORT_W_PER_K=30000 cố định, trong khi reward thật chuẩn hóa cost/carbon theo các mẫu số và trọng số khác. R05 giảm proxy cục bộ chưa chắc giảm loss thực. Aggregate phù hợp với cơ chế này nhưng chưa chứng minh nguyên nhân duy nhất; không có đủ per-row trajectory traces/counterfactual để khẳng định.

Đầu vào policy metadata không có đầy đủ reward normalization/tariffs/weights. Không truy cập reward object/config hay future sensors trong inference để sửa proxy. Không gắn nhãn Fairbanks/heating làm trigger dựa vào năm cặp building/climate đã xem.

## 2. SciSpace nghiên cứu được gì ở đây?
Đã tìm kiếm, đọc abstracts/record và trích xuất methods/limitations của bốn tài liệu. Chưa đọc toàn bộ PDF, chưa tái lập paper. Không mượn số tiết kiệm năng lượng của paper làm kết quả dự án.

| Tài liệu | Ý tưởng lấy được | Áp dụng cụ thể | Điều không được suy ra |
| --- | --- | --- | --- |
| [Serale et al.,2018 — MPC for building/HVAC](https://scispace.com/papers/model-predictive-control-mpc-for-enhancing-building-and-hvac-3bxzsgstnj?utm_source=chatgpt&utm_medium=tool) | Comfort và energy là mục tiêu có thể xung đột; formulation quyết định cách tradeoff | Báo từng reward component và phân biệt proxy với official objective | Chưa phải triển khai multi-step MPC hoặc chứng minh tối ưu |
| [Ma et al.,2015 — stochastic HVAC MPC](https://scispace.com/papers/stochastic-model-predictive-control-for-building-hvac-20m55w3uby?utm_source=chatgpt&utm_medium=tool) | Bất định tải và tradeoff complexity/conservatism | Đo cả activation/rejection; bộ lọc chặt có thể không cải thiện | Chưa có disturbance distribution/chance constraints ở R06 |
| [Wabersich & Zeilinger,2018 — predictive safety certification](https://scispace.com/papers/linear-model-predictive-safety-certification-for-learning-3duu1anyga?utm_source=chatgpt&utm_medium=tool) | Kiểm phương án được đề xuất trước khi áp dụng; cần backup/feasibility | Giữ baseline nếu đề xuất không qua bộ lọc | R06 không có robust reachable tube/safe terminal set; không có safety guarantee như paper |
| [Laroche et al.,2019 — SPIBB](https://scispace.com/papers/safe-policy-improvement-with-baseline-bootstrapping-3rpd0a9nu6?utm_source=chatgpt&utm_medium=tool) | Cải tiến quanh baseline và giữ baseline khi evidence chưa đủ | R04 là reference, candidate phải có evidence trước promote | Không triển khai SPIBB: không count state-action MDP/confidence bound; không hứa high-probability improvement |

Đóng góp nghiên cứu của nhóm là đặt câu hỏi từ lỗi đo được, chuyển ý tưởng bộ lọc quanh baseline sang các thành phần có sẵn trong grid HVAC, khai báo phép thử trước và báo cả kết quả âm. Không tuyên bố phát minh MPC/safety filter/SPIBB hoặc thuật toán mới toàn cầu. B chịu trách nhiệm liên kết evidence, định nghĩa metric và giới hạn suy luận; A hiện thực chọn row; C đóng gói và kiểm composition. Việc phân vai không tự xác nhận từng người đã viết code nếu chưa có log thực tế.

## 3. Công thức và bản chất R06
Ký hiệu x là trạng thái hiện tại của controller; i là một row của grid pressure/supply/recirculation. R04 chọn i0 theo score gốc trước trim rồi áp trim giữ lưu lượng mọi zone. R06 lấy đúng winner đó làm reference; nếu winner là OFF, giữ OFF.

Với ON, fan sau trim:

    p_trim(i) = max(PRESSURE_FLOOR, p(i)*max_z(damper(i,z))**2)
    F(i) = air(i)/AIR_WK*p_trim(i)/FAN_EFFICIENCY*(2-recirculation(i))
    J(i) = ELECTRIC_WEIGHT*(F(i)+chiller(i)) + sum_z coil(i,z)
           + COMFORT_W_PER_K*sum_z miss(i,z)

Tập D chứa row có F(i)<=F(i0), chiller(i)<=chiller(i0), coil(i,z)<=coil(i0,z) và miss(i,z)<=miss(i0,z) với MỌI zone z. Không chỉ so tổng coil/miss: giảm zone1 không được che tăng zone2. Baseline thuộc D. Tìm argmin J trong D; chỉ thay nếu J giảm quá ngưỡng tie số học1e-12*max(1,abs(J(i0))). Ngưỡng chỉ chống tie, không cho tăng thành phần và không tune theo score.

Vì các trọng số proxy không âm, dominance này kéo theo J không tăng ở cùng x. Đây là phát biểu đại số về proxy; hai controller sau khi chọn action khác nhau không còn đi cùng quỹ đạo. Không suy ra comfort thật không tăng hay return cả episode cải thiện. Bộ lọc có thể quá chặt: nếu không có rank change full-suite, báo no-op và KEEP_R04.

## 4. Đọc code
- guarded_rank.py: reset/GUARD_KEYS; tính native winner; posttrim fan; mask eligible theo từng zone; giữ tie/OFF; diagnostic các đề xuất bị loại và max increase.
- rank_trim.py: kế thừa grid/thermal dynamics/trim từ R05, source không sửa.
- evaluate_nmindui_r06.py: chỉ đăng ký R04/R06 và bind diagnostics producer.
- run_nmindui_r06.py: profile có scope, phục hồi globals finally, gate component_guard fail-closed với count thiếu/type sai/NaN/tăng proxy/OFF->ON.
- build_kaggle_r06_cpu.py: payload Git archive source sạch và pins; classifier yêu cầu đúng đủ7gate bool.
- build_r06_milestone.py: notebook competition tự chứa5source, R04 mặc định giữ hash cũ, lựa chọn R06 tường minh.

Code mới tách nhánh; simulator/reward/default/R04/R05 không đổi. component_guard_enabled=False dùng đường R04. Tất cả code có hỗ trợ AI; kiểm chứng runtime mới do user thực hiện.

## 5. Thứ tự kiểm chứng và đóng góp B
1. User chạy unit mới và regression tests theo team/R06_KAGGLE_GUIDE.md. Hiện NOT RUN; AST không thay thế pytest.
2. Khóa source và thực hiện R04/R06 trên cùng5ca,10arms,8640steps. Gate gain>=0.1%; total regression<=1e-7; comfort<=1e-6; activation/rank change/provenance/guard đạt. Không sửa threshold sau khi xem kết quả.
3. Tải cả summary/results; audit hashes, nguồn, inputs,10arms,component reconciliation,counters và mọi gate; báo từng ca.
4. Chỉ promote khi có đầy đủ bằng chứng. DEV-SMALL này đã dùng để thiết kế, không là holdout độc lập; kết quả leaderboard phải ghi riêng.

B đóng góp ở bước1/3 là kiểm hợp đồng dữ liệu/metric/provenance; bước2 là protocol và chống cherry-pick; bước4 là quyết định có bằng chứng. Hiện chưa có benchmark R06 hoặc gain để ghi report. Không ghi nhân-hours từ CPU/walltime.
