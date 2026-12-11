# Bàn giao thử nghiệm HVAC M39–M41 · 11/12/2026

**Quyết định: giữ R04 làm baseline.** Bản nhóm đã báo trên Kaggle là 0.00952 cho cả R04 và R15/M29 (số hiển thị làm tròn). Mục tiêu là 0.00938. M39–M41 đã có kết quả mô phỏng DEV ngắn và notebook nghiên cứu. Chưa có full 5 ca × 8.640 bước, xác minh gateway Kaggle thật hoặc điểm Kaggle cho các bản này.

## Nhận đúng nhánh và kiểm bàn giao

Nhánh bàn giao là `codex/independent-occupancy-observer`. Commit controller công bố là `dec012a72b1e60d2d7d4c3415efc64397cc6ca0f`. Từ thư mục cha, clone riêng để giữ nguyên checkout đang làm.

```sh
git clone --single-branch --branch codex/independent-occupancy-observer https://github.com/24021368-DucAnh/smart-buildings-hvac-2026.git hvac-m39-m41
cd hvac-m39-m41
git status -sb
git rev-parse HEAD
python -m team_tools.verify_m39_m41_handoff
```

Lệnh kiểm chỉ dùng thư viện chuẩn Python. Kết quả mong đợi là năm dòng tên notebook và control SHA-256. Cả năm bản nằm dưới [team/submission/experimental](submission/experimental). Dùng `manifest.json` cạnh **đúng notebook** để tra notebook hash, control hash và nguồn ghép. Một số metadata kế thừa template cũ. Manifest bên cạnh và hash của các cell chạy là căn cứ đối chiếu. Tất cả đều ở mức `PREPARED_NOT_KAGGLE_VERIFIED`.

## Nguồn và phần nhóm thực hiện

Nhóm từng tự xây base A/B trước khi tích hợp nmindui V2. Xem [lịch sử phát triển](DEVELOPMENT_LOG.md), [provenance nmindui](research/nmindui_20261209/PROVENANCE.json) và NOTICE cùng thư mục. R04 bổ sung pressure trim bảo toàn lưu lượng từng zone. Đối chứng cũ R01/R04 ghi nhận mean loss DEV_SMALL giảm khoảng 0,12137%. Các số ở bảng dưới lấy R04 làm mốc.

| Mốc | Câu hỏi, triển khai và đối chứng |
|---|---|
| M39 | Tách 6 tham số ước lượng nhiệt của elreyleon V10 khỏi 17 tham số quyết định. Chạy đủ bốn tổ hợp trên cùng pressure trim. Giá trị tham số thuộc tác giả nguồn. Câu hỏi, thiết kế ablation và kiểm tương tác do nhóm thực hiện. [Code](research/nmindui_20261209/v10_split.py) |
| M40 | Hai bộ ước lượng nhận cùng lịch sử lệnh gió, cấp nhiệt và chế độ. Nhóm tách tín hiệu suy luận occupancy khỏi trạng thái dùng để điều khiển HVAC. Chỉ một controller phát lệnh. So hai cấu hình chéo với hai cấu hình cùng bộ ước lượng của M39. [Code](research/nmindui_20261209/independent_observer.py) |
| M41 | Replay Denver trên lệnh đã phát cho thấy 11/12 cảnh báo quá nóng riêng của bộ ước lượng R04 đã xảy ra. Nhóm thiết kế kiểm tra lệnh dự kiến bằng mô hình thứ hai. Chỉ chấp nhận lệnh thay thế khi sai lệch dải nhiệt dự báo giảm ở mô hình phụ và không tăng ở mô hình chính. [Code](research/nmindui_20261209/upper_comfort_check.py) |

Nguồn ngoài: [nmindui V2](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497), [elreyleon V10](https://www.kaggle.com/code/elreyleon/alifeofavibecoder?scriptVersionId=379305987). Nghiên cứu, code và bàn giao có hỗ trợ AI. Chưa phân bổ giờ công hoặc tác giả cá nhân cho các thay đổi này.

## Bằng chứng và quyết định

Chín lượt mô phỏng mới, mỗi lượt 2.016 bước, một worker, một thread, zero guards. Hai cấu hình tham chiếu M40/M41 được dùng lại sau khi kiểm nguồn, đầu vào và CSV. Gain dương nghĩa là loss giảm so với R04 cùng ca. Comfort là thay đổi thành phần **đã nhân trọng số**. Ngưỡng tăng tối đa là 0,000001.

| Ca | Cấu hình | Mean loss | Gain | Kết luận |
|---|---|---:|---:|---|
| Fairbanks | R04 tương đương | 0,038227653388 | — | Mốc |
| Fairbanks | M39 chỉ observer | 0,038122331561 | 0,276% | Comfort giảm 0,000003208. Qua pilot đầu |
| Fairbanks | M39 chỉ decision | 0,037775235383 | 1,183% | Comfort tăng 0,000040119. Dừng |
| Fairbanks | M39 cả hai | 0,037805670465 | 1,104% | Đối chứng tương tác |
| Atlanta | R04 tương đương | 0,004480228847 | — | Mốc |
| Atlanta | M39 chỉ observer | 0,004437465260 | 0,954% | Cost và carbon giảm. Comfort tăng 0,000004113. Dừng |
| Fairbanks | M40 chỉ đổi bộ suy luận occupancy | 0,038127849663 | 0,261% | Comfort giảm, loss cao hơn parent M39. Dừng |
| Fairbanks | M40 chỉ đổi bộ điều khiển nhiệt | 0,038338201678 | −0,289% | Loss và comfort đều xấu đi. Dừng |
| Fairbanks | M41 kiểm tra lệnh | 0,038122331561 | 0,276% | 0 lần sửa lệnh. Gain riêng so với M39 bằng 0. Dừng |

Gate Fairbanks yêu cầu gain ≥ 0,1%, delta loss ≤ 1e-7, delta weighted comfort ≤ 1e-6, integrity và activation. M40/M41 còn phải vượt parent M39 trên 1e-7. Atlanta chỉ kiểm regression. Ở Fairbanks M39, tiến trình điều phối ban đầu bị gián đoạn. File kết luận là `split-fairbanks-01/reconciliation.json`, đã kiểm cả bốn CSV và cửa sổ thực thi. Receipt ban đầu chỉ chứa một phần kết quả. Mỗi arm chỉ chạy một lần.

**Kiểm toán ngoại tuyến.** Gói riêng đi cùng bàn giao tên `HVAC_M39_M40_M41_Closed_Loop_Evidence.zip`, SHA-256 `d40e693b94992318222a486132a72bf7c1d9e4242a0182c724ec631e574b6361`. Người giữ gói chia sẻ cho teammate qua kênh riêng của nhóm. Git lưu kết quả tổng hợp, mã kiểm và notebook sạch. Sau khi nhận ZIP, truyền đường dẫn thực vào lệnh dưới. Lệnh kiểm hash gói, từng mục trong inventory, năm notebook và tính lại bốn đại lượng từ chín CSV.

```sh
python -m team_tools.verify_m39_m41_handoff ../HVAC_M39_M40_M41_Closed_Loop_Evidence.zip
```

Freeze từng thí nghiệm ghi trong receipt: M39 `170244056a3fe03bab7c710df3da63d828b52105`, M40 `1331c181fc212b0f6daa773f2e6182c9560eea24`, M41 `6eedfc2c1c62673442c2c40261e66f30163e4929`. Đây là SHA lúc chạy. Các bundle trong gói riêng phục vụ đối chiếu với lịch sử source lúc đo. Các runner tương ứng là `team_tools.v10_split_screen`, `team_tools.independent_observer_screen` và `team_tools.upper_check_screen`. Đọc tham số bằng `python -m <module> --help`. Việc xác minh gói trên không khởi động simulator.

## Việc tiếp theo cho đồng đội

1. Đối chiếu hai arm Atlanta ở các bước 06:xx. Khung giờ này đóng góp khoảng 90,45% phần weighted comfort tăng. Trong 60 bước khung giờ này có người, tổng vượt 297 K trên 79 phòng lại giảm từ 8,218 xuống 2,308 K-bước. Đối chiếu timestamp phát lệnh, timestamp nhiệt độ, phân bổ người từng phòng và bước tính productivity trong evaluator để xác định phòng và thời điểm thực sự đóng góp penalty. Chỉ dùng occupancy chi tiết làm nhãn phân tích ngoại tuyến.
2. Chỉ thiết kế controller tiếp khi giải thích được dấu ngược trên và có tín hiệu hợp lệ lúc inference. Đóng băng source, so module bật/tắt trên cùng parent, khai báo ngưỡng và hạn chạy trước pilot. Giữ R04 làm chuẩn. Nếu đổi upstream, dùng đối chứng 2 × 2 để tách gain module nhóm.
3. Xem mỗi mốc là **nhánh + policy + SHA**, nhất là với R09/R10/R11 trùng tên lịch sử. Không dùng số DEV để dự báo số leaderboard. Các kết quả trên chưa đủ điều kiện mở full, frozen holdout hoặc submit.
