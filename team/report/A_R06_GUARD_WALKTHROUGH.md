# A — Hiểu R06 qua phương án, công thức và ví dụ tính tay

Ngày10/12/2026. Controller đang chạy Kaggle được giữ nguyên. Đây là giải thích source đã khóa c5cdc33, không có thí nghiệm mới. Tài liệu/code có Codex hỗ trợ; vai A nên tự kiểm công thức và diễn đạt bằng hiểu biết của mình. [Nghiên cứu và nguồn](../research/nmindui_20261209/R06_RESEARCH.md).

## 1. Từ bài toán nhiệt tới việc chọn row
Mỗi300giây, controller kế thừa cập nhật observer/online identification, ước lượng tải và thermal state rồi xét grid áp suất AHU p, supply setpoint s, tỷ lệ hồi lưu r. Mỗi row tạo conductance từng zone, coil, chiller và sai lệch khỏi dải nhiệt. R06 không học lại mô hình hoặc thêm horizon MPC; chỉ sửa bước chọn row trong grid có sẵn.

Trong source, air=sum(conductance_z) có đơn vị W/K; AIR_WK=1.2×1006 chuyển air thành lưu lượng Q=air/AIR_WK m³/s. Công suất quạt proxy:

    F = Q × max(p,200) × (2−r) / 0.90
    J = 1.9 × (F+chiller) + sum_z coil_z + 30000 × sum_z miss_z

F/chiller/coil là các đại lượng power proxy; miss có đơn vị K. Hệ số1.9 và30000 là trọng số kế thừa để xếp hạng, không phải tariff/carbon price đã fit của nhóm và không trực tiếp là official loss. Không diễn giải J như đơn vị tiền.

Đóng góp thuộc A trong mốc này là kiểm tra ý nghĩa từng array/hệ số, giải thích winner native và sự thay đổi khi rerank. Observer, thermal equations và các hệ số trên là phần kế thừa, không nhận là phát minh mới của nhóm.

## 2. R04 đã làm gì và vẫn giữ vai trò gì?
Với d_z là damper, qmax_z là rated flow, mô hình native cho:

    q_z = d_z × qmax_z × sqrt(p/2000)
    p_trim = max(200, p × max_z(d_z)²)
    d_trim_z = d_z × sqrt(p/p_trim)

Khi có thể trim, d_trim_z×sqrt(p_trim)=d_z×sqrt(p): flow từng zone trong cùng plan giữ nguyên theo mô hình này. R04 chọn row theo fan trước trim rồi mới trim. R05 tính fan sau trim trước khi chọn row. Khi đổi row, flow/thermal state có thể đổi; bảo toàn flow trong một row không chứng minh hai controller khác row sẽ có cùng trajectory.

Đóng góp nhóm ở R04 là thích nghi ý tưởng giảm pressure của teammate thành trim xét mọi zone và hệ thống kiểm chứng. Gain R04 so R01 đã audit0.1213676536% trên DEV-SMALL; không chuyển con số này sang R06 hoặc leaderboard.

## 3. Vì sao R05 có thể chọn phương án bất lợi?
Ví dụ synthetic dưới đây chỉ minh họa scorer, không là dữ liệu simulator. Q=0.5m³/s, r=0.7, chiller=20 cho cả hai row, damper max lần lượt1 và0.5. Áp suất row0=400Pa, row1=800Pa. Khi trim, row0 vẫn400Pa, row1 còn200Pa.

| Đại lượng | Row0 tham chiếu | Row1 tốt theo từng thành phần |
| --- | ---: | ---: |
| Fan trước trim | 288.888889 | 577.777778 |
| Fan sau trim | 288.888889 | 144.444444 |
| Coil từng zone | (10,0) | (9,0) |
| Miss từng zone | (0.001,0) | (0.001,0) |
| J trước trim | 626.888889 | 1174.777778 |
| J sau trim | 626.888889 | 351.444444 |

Nếu cost_OFF=1500, R04 chọn row0. R05 chọn row1. R06 cũng nhận row1: fan giảm, chiller bằng, coil mọi zone không tăng, miss mọi zone bằng. Đây là ca test_accepts_strict_component_dominance.

Thay row1 bằng coil=(15,0),miss=(0.002,0), J sau trim vẫn chỉ387.444444. R05 vẫn đổi row; R06 loại vì coil/miss tăng dù J thấp hơn. R06 không tự biết mức đổi chác này xấu trên reward thật; nó chủ động thu hẹp tập phương án để kiểm giả thuyết tránh tradeoff. Đó là lý do cần đối chứng full.

Nếu cost_OFF=400, R04 chọn OFF, còn R05 có thể chọn row1ON vì351.444444<400. R06 giữ OFF của R04. Đây là lựa chọn thiết kế bảo thủ, không chứng minh OFF tối ưu.

Đóng góp A cần trình bày là chuyển lỗi đo được thành điều kiện lựa chọn có thể kiểm bằng fixture, gồm cả chi phí cơ hội của bộ lọc. Không dùng ví dụ synthetic làm evidence tiết kiệm thật.

## 4. Công thức bộ lọc và giới hạn chứng minh
Lấy i0 là winner R04 tại trạng thái x hiện tại. Nếu i0 là OFF, trả OFF. Với ON, tập D gồm row i thỏa:

    F_i <= F_i0
    chiller_i <= chiller_i0
    coil_iz <= coil_i0z  với mọi z
    miss_iz <= miss_i0z  với mọi z

Chọn row có J sau trim nhỏ nhất trong D; chỉ đổi khi giảm hơn1e-12×max(1,abs(J_i0)). Nếu không có, giữ i0; tie giữ i0. Với trọng số proxy không âm, điều kiện từng thành phần kéo theo J không tăng ở cùng x. Đây là chứng minh đại số về dự đoán cục bộ; chưa có định lý về cumulative loss hoặc comfort thực.

So từng zone có ý nghĩa: coil (10,0)→(0,1) giảm tổng10→1 nhưng tăng zone2, nên bị loại. Miss (0.001,0)→(0,0.0005) cũng bị loại dù tổng nhỏ hơn. Không đổi điều kiện này theo building/climateID hoặc nới tolerance sau khi xem kết quả.

Sau một action khác, trạng thái và observer tương lai khác. R06 không chạy một bản R04 song song trên trajectory riêng: i0 là quyết định R04 giả định ngay trên trạng thái R06 đang đi qua. Vì thế diagnostics 'R05 proposal' cũng ở trạng thái này, không tái lập số rank changes của trial R05 cũ.

Đóng góp A là chỉ ra điều gì đã chứng minh (proxy, cùng trạng thái) và điều gì cần đo (return, meter,comfort,activation). Không gọi bộ lọc là safety guarantee, MPSC hoặc SPIBB.

## 5. Đi qua code và kiểm tra

| Source / đoạn logic | Đầu vào→đầu ra | Fixture quan trọng |
| --- | --- | --- |
| guarded_rank.py: native cost/argmin | grid→i0 hoặcOFF | OFF lock,tie |
| post_fan/eligible | vectors/matrices→maskD | chiller,coil/missperzone |
| improving/argmin | maskD+score→row hoặc i0 | strictdominance,tie |
| reset/diagnostics | episode→counters zero | reset,accepted==rank_changed |
| ranking_trim_enabled=False | get_action→đườngR04 | flag-off action identity |
| R05 dispatch kế thừa→R04 trim | row→thermalplan/action | single-grid thermal/trim parity |

Source: team/research/nmindui_20261209/guarded_rank.py; test: tests/test_r06_component_guard.py. User báo32passed,1skipped cho suite đã hướng dẫn; [receipt](../research/nmindui_20261209/R06_USER_UNIT_EVIDENCE.json) ghi rõ phạm vi/giới hạn output. Không có unit mới của mốc tài liệu/offline này được chạy bởi agent.

## 6. Khi trình bày với thầy
Có thể nói: “Nhóm đã có base điều khiển và hạ tầng dữ liệu trước khi tích hợp controller tham chiếu. Sau khi xây R04 và đo cải thiện, nhóm thử đưa fan cost sau trim vào chọn phương án ở R05. Kết quả âm cho thấy sửa proxy cục bộ chưa đủ. R06 kiểm giả thuyết chỉ chấp nhận row trội theo từng thành phần so với R04. Nhóm công bố cả điều kiện chấp nhận và kết quả không cải thiện.”

Nếu R06 chưa audit thì dừng ở 'đang kiểm giả thuyết'; không nói đã cải thiện. Nếu full không đổi row, thừa nhận bộ lọc quá bảo thủ trong phạm vi đã đo. Vai A/B/C và hỗ trợ AI phải khớp log làm việc thực tế, không suy từ tác giả commit.
