# R15: tách hai nguồn regression trước khi phát triển tiếp

Người dùng báo M29 đang chạy hoặc chờ chấm trên Kaggle. Đây là **trạng thái do người dùng cung cấp**, chưa có version URL hoặc điểm mới để kiểm độc lập. Giữ nguyên M29, R04 và mọi controller; không mở thêm full benchmark cho mốc này. Mục tiêu 0.00938 chưa đạt.

R08 vừa được người dùng gửi lại: ZIP SHA256 `06737548482f2bc310180d05e349c128ec040fddb4a165a839fed45059ae5f78` khớp bản đã raw-audit; JSON dán khớp summary trong ZIP. Kết luận cũ vẫn là VERIFIED / KEEP_R04, mean loss tăng 0.00588764%. Không chạy lại R08.

## Bằng chứng mới

Đã so ba báo cáo đồng đội: R13 recovery, R14 two-step pulse và R15 tổ hợp. Công cụ kiểm đủ năm ca, mười artifact identities, 8640 bước, số hữu hạn, mean/delta/component arithmetic và reported R04 CSV hashes đồng nhất. Nguồn component của hai cha khớp với phần tương ứng trong R15; toàn bộ bảy source files R15 khớp manifest M29.

`pressure_trim.py` không giống byte giữa R13 và R14/R15: phần trim được tách thành helper. Công cụ chỉ chuẩn hóa đúng phép tách đó bằng cách inline helper trong AST, rồi đối chiếu toàn module. Nó không chứng minh mọi subclass có hành vi tương đương. MRO/imports của wrapper R15 cũng được kiểm. Thay đổi dependency được công khai thay vì gọi toàn bộ source là giống nhau.

Đây là **đối chiếu báo cáo và source**, chưa thay cho audit độc lập bộ raw mười arms. Reported CSV hashes là thông tin từ các báo cáo; công cụ không có raw CSV R13/R14/R15 để xác thực lại chúng.

| Ca | Delta loss R15−R13 | Comfort | Cost | Carbon | Pulse plans R15 | Reported candidate CSV R13/R15 giống nhau |
|---|---:|---:|---:|---:|---:|---|
| Fairbanks | 0 | 0 | 0 | 0 | 0 | Có |
| Denver | −6.258063308e-5 | −6.290550192e-5 | +8.841253239e-8 | +2.364506131e-7 | 75 | Không |
| Phoenix | +2.900783852e-6 | +3.867614027e-7 | +1.253655436e-6 | +1.260368794e-6 | 38 | Không |
| Atlanta | 0 | 0 | 0 | 0 | 0 | Có |
| Singapore | 0 | 0 | 0 | 0 | 0 | Có |

Delta là chênh lệch weighted loss trung bình mỗi bước trong cùng ca. Giá trị âm tốt hơn. Số pulse là plan được chọn, không phải số ngày hoặc số thí nghiệm độc lập.

## A — Không sửa hai vấn đề bằng một guard pulse

Atlanta không chọn pulse và có reported reward CSV giống R13. Regression ở đây đã có trong dòng adaptive empty-confirm/recovery, không được quy cho pulse. Recovery preheat extra steps ở Atlanta bằng 0; cần phân biệt việc xác nhận ngày vắng sớm với kéo dài preheat sau ngày vắng.

Phoenix có 38 pulse; so R13, cả comfort/cost/carbon đều xấu hơn. R14 độc lập cũng regressed ở Phoenix. Đây là bằng chứng ưu tiên kiểm cơ chế pulse tại ca này, chưa xác định sự kiện hoặc phương trình cụ thể gây ra toàn bộ chênh lệch.

Denver tốt hơn chủ yếu nhờ comfort. Khi thêm pulse vào R13, weighted cost và carbon đều tăng nhỏ. Vì vậy không dùng diagnostic `pulse_predicted_saved_W_steps` để khẳng định đã tiết kiệm energy thật. Proxy dự báo giảm nhưng kết quả năng lượng tổng trajectory không xác nhận nhận định đó.

Đóng góp A ở mốc này là tách đúng cơ chế cần kiểm và bác bỏ cách sửa chung thiếu căn cứ. Chưa có controller mới hoặc bảo đảm tương lai.

## B — Tổ hợp không cộng gain tuyến tính

Phần tương tác `R15−R13−R14+R04` bằng −5.011630290e-7 ở Denver và +1.841963947e-7 ở Phoenix. Ba ca còn lại bằng 0. Dù từng component source được giữ nguyên, state nhiệt và observer làm trajectory của tổ hợp khác việc cộng hai kết quả riêng.

Nếu giả định chỉ đưa hai delta loss dương của R15 về 0, giữ nguyên tất cả ca khác, mean DEV improvement chỉ tăng **0.00581559 điểm phần trăm**, từ **0.40998596% lên 0.41580154%**. Đây là phép tính ưu tiên công việc, không phải controller khả thi, upper bound cho mọi cải tiến hoặc dự báo leaderboard.

Do đó không dành một full trial chỉ để đổi hai nhánh theo city ID rồi gọi đó là lộ trình chính đến 0.00938. Việc sửa regression vẫn có ích cho độ vững, nhưng cần một đòn bẩy lớn hơn nếu điểm thật của M29 còn cách xa mục tiêu. [Fuel budget đã raw-audit](OBJECTIVE_ALIGNMENT_20261211.md) cho thấy gas chiếm khoảng 77.6% mean DEV loss cũ; đây là tỷ trọng weighted loss, không phải tiền hoặc kWh.

Đóng góp B là công cụ tái lập, kiểm metadata/source/dependency và phép phân rã có thể bác bỏ. Các tests dùng dữ liệu tổng hợp chỉ để bắt lỗi, không là evidence tăng điểm. Code/phân tích/tests có Codex hỗ trợ; không nhận code R15 của nhánh đồng đội là phần mới do người B tự viết.

## C — Thứ tự tiếp theo trong hôm nay

1. Giữ nguyên M29 đang chờ chấm; khi có version URL và score, đối chiếu đúng control hash rồi mới kết luận. R04 vẫn là baseline có bằng chứng. Không chạy lại full R08 hoặc tự merge các controller.
2. Nếu điểm M29 chưa đủ, A thu planned pulse cùng dự báo T1/T2 và plan thực ở bước kế tiếp, kiểm xem bước coast OFF dự báo có xảy ra. B tách sai số nhiệt, đổi load/weather và các phần năng lượng. Đây là chẩn đoán cần telemetry mới; chưa được thực hiện trong mốc này.
3. Muốn một nhánh mới đủ sức tác động lớn, ưu tiên sửa mô hình nhu cầu nhiệt/heat delivery và accounting gas–storage theo horizon. Phải chứng minh bằng pilot source-bound trước full; không chỉ làm grid dày hơn hoặc thay hệ số 1.9 sau R12/R17 đã thất bại.
4. C giữ R04/M29/source hashes, ghi điểm thật và deadline trước 23:59. Không suy score từ DEV. Nếu chưa đủ bằng chứng, giữ bản chính đã kiểm.

```mermaid
flowchart LR
  A[R13: empty confirm + recovery] --> C[R15: combination]
  B[R14: two-step pulse] --> C
  C --> D[Source-bound reported ablation]
  D --> E[Atlanta: present without pulse]
  D --> F[Phoenix: pulse-associated regression]
  D --> G[Denver: comfort gain; cost/carbon rise]
  C --> K[M29 competition score pending per user]
  K --> R[Source/score review; R04 remains baseline]
```

## Tái lập offline

Sau `git fetch origin`, chạy từ repo với Python có sẵn:

```powershell
python -B -m pytest -q -p no:cacheprovider tests/test_analyse_r15_ablation.py
python -B -m team_tools.analyse_r15_ablation --output artifacts/r15-ablation-new
```

Output phải là thư mục mới. Tool dùng Git revisions cố định và Python standard library, không chạy simulator, tải dữ liệu hoặc gọi Kaggle. [JSON/MD và hashes](r15_ablation_20261211/MANIFEST.json) lưu kết quả mốc này; [source](../../team_tools/analyse_r15_ablation.py), [tests](../../tests/test_analyse_r15_ablation.py). Không tạo notebook competition mới vì prediction không đổi; M29 control SHA vẫn `169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6`.
