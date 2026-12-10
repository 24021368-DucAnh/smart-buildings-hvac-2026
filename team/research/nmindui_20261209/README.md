# ThermoShift: tích hợp nmindui — bàn giao ngày 09/12/2026

## Trạng thái hiện tại

Đọc [mục lục dự án](../../HANDOFF_20261210.md) để chọn notebook và tài liệu.
R04 đã có đối chứng đầy đủ; R05 đã audit và quyết định KEEP_R04.
[Báo cáo R04](R04_RESULTS.md) · [Báo cáo R05](r05_verified_20261210/R05_RESULTS.md).

Phần bên dưới là bàn giao R01/R02/R03 ngày 09/12, giữ để tra nguồn và lịch sử.

## Bản R01 tại thời điểm bàn giao

**R01 là bản đã kiểm đủ local và có notebook tự chứa. R02/R03 vẫn là nghiên cứu.**

- [Notebook R01](../../submission/Team3_ThermoShift_R01_20261209.ipynb): chính xác
  cùng bytes với file user báo đã nộp; không phải một bản nâng cấp mới để nộp lại.
- [Manifest R01](R01_MANIFEST.json): SHA-256
  `57fbd5f20d29975da602df2d5e62257b9e2a69726721f8f380713fd2f9131f56`.
- Mục tiêu Kaggle: **loss <= 0.00936**. Điểm Kaggle của nhóm cho R01 chưa được
  xác minh. Public0.00953 là số quan sát trên trang upstream ngày09/12, không phải
  kết quả đạt được của nhóm hoặc lời bảo đảm cho bản này.

Không cần đợi Kaggle để nghiên cứu tiếp, nhưng không đổi nhãn một bản kiểm chưa
đủ thành bản tốt hơn. Lượt bàn giao này không tự nộp notebook hoặc chọn final.

## Controller hoạt động thế nào?

Source kế thừa: [nmindui / SmartBuildingbynmindui V2](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497), Apache-2.0.
File [nmindui_original.py](nmindui_original.py) giữ nguyên bytes controller gốc,
SHA-256 `43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b`.

1. Observer nhận dạng cân bằng nhiệt từng phòng online và bù cảm biến trễ một
   bước. Nó giải thích biến thiên nhiệt vừa quan sát bằng lệnh cách hai lần gọi,
   rồi dùng lệnh gần nhất để ước lượng trạng thái hiện tại.
2. Dispatch thử360 tổ hợp áp suất, nhiệt độ cấp và hồi lưu cho mỗi AHU; tính
   damper, coil, chi phí và comfort gần đúng. Pump/valve theo nhu cầu coil.
3. Occupancy sensing dùng tổng số người và tín hiệu nhiệt để suy phòng đã trống.
   Đây là suy đoán có điều kiện, không phải quyền truy cập occupancy ẩn từng phòng.

R01 trong [policy.py](policy.py) sửa `reset()` để xóa `last_action`: tránh trả lại
lệnh của episode trước nếu lần gọi đầu episode mới gặp lỗi. Trên đường chạy hợp
lệ, action R01 giữ nguyên logic upstream. Không có mạng/API LLM trong inference.

## Kết quả đã đo

[R01_FULL_RESULTS.json](evidence/R01_FULL_RESULTS.json) có đủ5 ca DEV-SMALL,
mỗi ca8640 bước, thời điểm gốc, warmup0, cùng evaluator được pin ở runtime local.

| Ca | R01 loss local |
|---|---:|
| Fairbanks / train1 | 0.042412084583 |
| Denver / train2 | 0.003660904813 |
| Phoenix / train4 | 0.001193742093 |
| Atlanta / train5 | 0.004022855235 |
| Singapore / train7 | 0.005367203363 |
| Mean, trọng số bằng nhau theo ca | **0.011331358017** |

Tất cả qua action contract, finite reward, không sửa observation và replay sau
reset/instance mới khớp bit. Notebook nhúng đã so khớp với source local trên576
observation lưu thật. Đây là local development, không thay Public/Private score.

## R02 và R03 đang ở đâu?

**R02** (`Team3HeatBalanceTrimPolicy`) thêm persistent cold-shortfall trim từ
HeatTrim V1 lên target R01. Hai pilot288 bước không có gain: Phoenix tăng loss
0.0042536%, Fairbanks tăng0.0196582%. Giữ code để đọc và tái kiểm, không khuyến
nghị nộp. [Số liệu pilot](evidence/R02_PILOT_RESULTS.json).

**R03** (`Team3ReturnMixPolicy`) giữ cách sinh candidate, rồi tính khí hồi theo
lưu lượng của chính candidate đó thay cho lưu lượng cũ. Supply, coil, comfort
và chi phí được tính lại nhất quán. [Thiết kế](R03_DESIGN.md),
[source](policy_next.py), [số liệu một phần](evidence/R03_PARTIAL_RESULTS.json).

- Fairbanks full: loss tăng0.0014334% so R01.
- Denver full: loss tăng0.3584825%.
- Phoenix full: loss giảm0.0419681%.
- Atlanta: timeout khi còn135.27 giây ngân sách job; chưa đủ episode.
- Singapore: chưa chạy.

**R03 INCONCLUSIVE: 3/5 ca, không có mean full-suite, chưa có notebook phát hành.**
Timeout không chứng minh thuật toán kém toàn cục; ba kết quả trên cũng chưa chứng
minh R03 tốt hơn. Không chạy lại ba cặp đã hoàn thành nếu tiếp tục bổ sung evidence.

## Teammate đọc và dùng source

Gói này nằm riêng trong `team/research/`, không thay controller mặc định, source
simulator/reward/evaluator hoặc bật B05/B06. Inference interface:

```python
from team.research.nmindui_20261209 import Team3HeatBalancePolicy

controller = Team3HeatBalancePolicy(building_meta_data, action_spec)
action = controller.get_action(obs)
```

Notebook R01 đã nhúng source và inference-server wrapper: attach competition data
trên Kaggle rồi chạy toàn bộ. Nếu teammate nghiên cứu R02/R03, import tên class
đó một cách chủ động; chúng không được đăng ký làm default hoặc gắn điểm R01.

Kiểm phần portable từ root repo, với môi trường dự án đã cài:

```text
python -m pytest tests/test_nmindui_integration.py -q
```

Tests dùng fixture tổng hợp và exact notebook, không cần raw dataset/log để kiểm
contract, reset, công thức, flag-off và notebook parity. Test pass không đồng nghĩa
với chạy lại full benchmark. Harness local có đường dẫn máy nên không đưa nguyên
vào public. [Runtime source hashes](evidence/RUNTIME_SOURCE_HASHES.json) cùng hash
CSV/replay/input trong summary ghi đúng nguồn đã đo; publication này chưa tuyên
bố tái mô phỏng5 ca trên main hiện tại.

## Attribution và việc tiếp theo

Giữ [LICENSE](LICENSE), [NOTICE](NOTICE), [PROVENANCE.json](PROVENANCE.json).
Controller nmindui và recurrence HeatTrim là code kế thừa; phần adapter, tests,
tooling và phân tích có hỗ trợ đáng kể từ Codex. Ollama qwen3.5:4b local chỉ hỗ
trợ đọc/tóm tắt báo cáo, không sinh điểm mô phỏng hoặc tự duyệt thuật toán.
Không suy giờ công cá nhân hoặc chữ ký teammate từ việc test pass.

Bước tiếp: đối chiếu score/version R01 khi có; nếu tiếp tục R03 thì giữ nguyên
source đã pin, hoàn thành riêng Atlanta/Singapore bằng run ID mới, so đủ roster
và kiểm tradeoff. Chỉ sau khi có gain đủ căn cứ mới đóng gói bản nộp kế tiếp.
Frozen holdout vẫn đóng. Dataset, raw logs/receipts, model binaries, credential và
đường dẫn máy cá nhân được giữ local.
