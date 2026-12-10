# R06: lọc phương án theo thành phần, tham chiếu R04

Status: DESIGN / NOT RUN. User delegated selecting and implementing a supported R06 direction. R04 stays the baseline. R05 evidence: team/research/nmindui_20261209/R05_RESULTS.md.

## Vì sao cần thử
R05 mean loss tăng 0.0054196016% trên DEV-SMALL: comfort tổng có trọng số giảm 0.30486460, cost tăng 0.14016237 và carbon tăng 0.19119990. Fairbanks/Denver vượt gate; Phoenix/Atlanta tốt hơn; Singapore gần bằng. Đây là phân rã kết quả, chưa xác định duy nhất nguyên nhân. Fan saved so với phương án chưa trim của chính policy không phải tiết kiệm R05 so với R04.

## Lựa chọn
Không hiệu chỉnh hệ số theo năm ca đã xem, không chọn policy theo ID khí hậu. Không lấy reward/config simulator làm feature. Trọng số, giá và mẫu số reward chưa được metadata công khai cung cấp đầy đủ. Chọn bộ lọc thành phần thay vì blend hệ số tùy ý hoặc xây stochastic MPC mới trong hạn báo cáo.

Tại trạng thái x, lấy i0 là winner R04 theo cost gốc trước trim (giữ thứ tự argmin và so sánh OFF). Giữ nguyên OFF nếu R04 chọn OFF. Với ON, tính fan sau trim F_i, chiller C_i, coil H_iz, miss M_iz. Phương án i hợp lệ khi F_i<=F_i0, C_i<=C_i0 và H_iz<=H_i0z, M_iz<=M_i0z với mọi zone z. Chọn argmin proxy sau trim trong tập hợp lệ; chỉ đổi nếu giảm lớn hơn 1e-12*max(1,abs(J_i0)). Baseline luôn hợp lệ, tie giữ baseline. Không cho tolerance tăng thành phần.

J_i = ELECTRIC_WEIGHT*(F_i+C_i)+sum_z H_iz+COMFORT_W_PER_K*sum_z M_iz.

Đây chỉ là quan hệ trên proxy ở cùng trạng thái, không bảo đảm reward, meter energy, comfort thật hoặc tổng return trên quỹ đạo. Không phải MPSC, SPIBB hay định lý safe policy improvement. R06 có thể không kích hoạt.

## Kiến trúc và hợp đồng
R06 subclass R05, chỉ thay _rank_candidates; tái sử dụng grid/thermal equations và trim R04. component_guard_enabled=False hoặc pressure_trim_enabled=False đi đường R04. Giữ nguyên simulator/reward/default policy. Reset mọi diagnostic. Đếm đề xuất R05, số bị loại, số đổi thực, max tăng từng thành phần và OFF->ON=0.

## Kiểm chứng đã khai báo trước
Unit: chấp nhận dominance thật; loại tradeoff chiller/coil/miss theo từng zone; OFF lock; tie; reset; flag-off identity; packaging source pins. User chạy unit tests; hiện NOT RUN. Đối chứng R04/R06 cùng năm ca DEV-SMALL, 8640 bước/arm, 10 arms, 1 worker/thread, 0 retry, 1800s/arm,14400s/batch. Preflight288 chỉ kiểm workflow. Gate gain>=0.1%, per-case delta loss<=1e-7, delta comfort<=1e-6, trim/rank activation, provenance, component guard (không tăng, OFF->ON=0). Không activation full hoặc không đạt gate: KEEP_R04; thiếu bằng chứng: INCONCLUSIVE. Không holdout, không tự submit.

## Nghiên cứu
Xem team/research/nmindui_20261209/R06_RESEARCH.md. SciSpace abstracts/extraction chỉ cung cấp cơ sở thiết kế; chưa đọc toàn văn hoặc tái lập các paper. Code và tài liệu mới có hỗ trợ Codex; không nhận định giờ công/tác giả của thành viên khi chưa có log.
