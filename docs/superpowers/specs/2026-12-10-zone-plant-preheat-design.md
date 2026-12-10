# Phối hợp preheat zone–plant: thiết kế đã chọn

Ngày: 10/12/2026. Nền đọc: `3ed9a1ab8b0f21471ba093687eb5226f9c8e9b91`.
User đã chọn hướng phối hợp preheat zone–plant và giao A/B/C thực hiện.
Tài liệu này khóa phạm vi để lập kế hoạch; **chưa có implementation hay kết quả mới**.

## Mục tiêu và giả thuyết

Kiểm tra liệu cho VAV, AHU và hot-water system dùng cùng dải comfort trong cửa sổ
chuẩn bị có cải thiện tổng loss so với preheat chỉ ở zone hay không. A hiện gọi
plant trước, rồi zone đổi dải mục tiêu; plant có thể vẫn nghỉ theo dải eco.
Nhật ký A ghi nhận hạn chế này, nhưng gain của can thiệp mới chưa được đo.

Đóng góp dự kiến là thiết kế/tích hợp/đánh giá cơ chế phối hợp trên nền PID-water+A;
không nhận thuật toán PID hoặc preheat nói chung là phát minh mới.

## Phương án

1. Tuning controller nmindui: nhanh nhưng khác mục tiêu phát triển từ A/B.
2. Mô hình nhiệt mới và lịch khởi động thích nghi: đáng nghiên cứu, khó kiểm chứng
   trước hạn kỹ thuật 11/12.
3. **Đã chọn:** mục tiêu preheat dùng chung, giữ nguyên PI/damper/lead time.
   Phạm vi nhỏ, có đối chứng trực tiếp và tận dụng hạ tầng B.

## Ràng buộc chung

- Python >=3.12; giữ dependencies/lockfile hiện có, không thêm package.
- Không sửa `smart_buildings/`, reward/evaluator/scenario chính thức hoặc R01.
- Giữ nguyên `ki=0.05`, `integral_limit=2.0`, `integral_decay=0.85`, damper cap0.35,
  ngưỡng mở thêm damper1.0K, luật lấy trung bình AHU và water-reset hiện tại.
- Cửa sổ60phút lấy từ `comfort_mode_soon` do environment cung cấp; không tự đổi
  thành30phút hoặc học lead time. Không sửa obs hoặc đọc state simulator ẩn.
- Ngoài cửa sổ preheat, các biến thể giữ logic plant cũ; không tiện sửa lịch cuối
  tuần/ngày lễ hoặc đổi từ mean sang worst-zone trong thí nghiệm này.
- Chỉ metadata quyết định indices/dimensions/normalizers. Action float32/int32,
  continuous[-1,1], discrete{0,1}; không sửa input obs/action.
- Reset/clone hygiene áp dụng giống nhau cho mọi arm; không nhận gain của các
  sửa lỗi nền là gain của phối hợp preheat.
- Một simulator worker, một numerical thread; run ID mới, không ghi đè receipt.
- Smoke288 bước; điểm suite chỉ khi đủ đúng5ca mỗi policy ×8640bước, finite reward,
  source/config/environment được pin. Frozen holdout không mở.
- Dữ liệu/CSV/raw logs ở `artifacts/` ngoài public Git; công khai code, docs, tests
  và evidence nhỏ đã lọc. Không suy person-hours từ runtime/commits.
- Khóa implementation/thí nghiệm tối đa20:00 ngày11/12/2026, Asia/Bangkok;
  báo cáo nộp23:30 ngày14/12. Các giờ này là lịch đề xuất, không phải thời gian đo.

## Giao diện khóa

`team/policy/preheat_context.py` (A):

```python
@dataclass(frozen=True)
class PreheatContext:
    low_K: float
    high_K: float

class PreheatSchedule:
    def __init__(self, metadata: Mapping[str, Any]) -> None: ...
    def resolve(self, obs: np.ndarray, *, enabled: bool) -> PreheatContext | None: ...
```

Resolve chỉ trả context khi enabled, đủ hai flag hữu hạn,
`comfort_mode_now < 0.5`, `comfort_mode_soon >= 0.5`, và metadata có comfort band
hữu hạn low<high. Thiếu flag/nonfinite flag/band không hợp lệ =>None; sai shape
obs so metadata =>ValueError trước khi điều khiển. Metadata map được cache lúc init.
Kiểm shape trước cả nhánh enabled=False. None nghĩa **không có override**,
không tự suy ra phải tắt mọi thiết bị.

`ZoneController(..., preheat_enabled: bool=True)` và
`adjust(obs, action, ctx: PreheatContext | None=None, *, ctx_resolved: bool=False)
-> dict[str,np.ndarray]`:
ctx hợp lệ + preheat_enabled => dùng ctx. None + enabled + ctx_resolved=False
giữ preheat legacy cho caller cũ. None + ctx_resolved=True nghĩa resolver đã xử lý,
không chạy lại rule legacy. Disabled => không áp preheat và bỏ qua override.
Ngoài preheat đọc sensor band với schedule fallback như cũ; A0 vẫn điều khiển
comfort trong giờ làm, chỉ tắt anticipation. Đây là lựa chọn giao diện của plan.
Giữ caller cũ `adjust(obs,action,{})`: dict rỗng + ctx_resolved=False được hiểu
như không truyền context. Zone file còn được nhúng trong notebook cũ: chỉ import
PreheatContext dưới TYPE_CHECKING bằng relative import và dùng quoted annotation/
structural validation; không thêm runtime package import hoặc `from __future__`
làm hỏng notebook concatenation. Test builder cũ vẫn phải đạt.
`reset()` xóa mọi zone integral. Output copy arrays; chỉ sửa VAV slots.
Context phải được resolver tạo; nếu caller truyền band không hợp lệ, raiseValueError.

`team/policy/preheat_policy.py` (C):

| Class / policy key | Zone preheat | Plant dùng context |
|---|---:|---:|
| `PreheatOffPolicy` / `preheat_off` (A0) | OFF | OFF |
| `ZoneOnlyPreheatPolicy` / `preheat_zone` (A1) | ON | OFF |
| `CoordinatedPreheatPolicy` / `preheat_joint` (A2) | ON | ON |

Mỗi class phải có `name` bằng đúng policy key trong bảng; evaluator dùng name
để tạo thư mục và summary, còn B02 tìm kết quả theo registry key.

Chung một `PreheatStudyPolicy(MemberAPolicy)` để reset, mapping và luồng action
giống nhau. Tính context một lần bằng zone_enabled cho cả3arm; zone nhận context
với ctx_resolved=True ở cả3arm, plant chỉ nhận ở A2. Gọi
**`PIDWaterResetPolicy.get_action(self, obs)`**
để lấy plant, rồi gọi zone.adjust đúng một lần. Không gọi thêm
`MemberAPolicy.get_action`, vì nó đã gọi zone và sẽ cập nhật tích phân hai lần.

A2 override ba hook của parent: `_ahu_error(obs,ctrl,low,high)`,
`_heating_shortfall(obs,low,high)`, `_recirculation(obs,ctrl,u,low,high)`.
Trong preheat thay low/high bằng context rồi gọi super; ngoài preheat gọi super
với nguyên tham số. Giữ nguyên mean aggregation/PID/pressure/water reset và thứ tự
quyết định của parent. Không hậu xử lý bằng cách chỉ ép discreteON. B review quyền
quyết định AHU/pump discrete; C không tạo một writer discrete độc lập sau parent.

Reset gọi parent, gán context=None và water-integral=0; xóa zone integral nếu
zone_controller đã tồn tại: parent constructor có thể gọi reset trước khi child
init xong. A1 phải bit-exact với MemberAPolicy hiện tại trên observation hợp lệ
từ instance mới, trước reset. Thêm golden fixture nhỏ từ source cũ trước khi sửa
ZoneController, không chỉ so với MemberAPolicy đã cùng đổi dependency. Các flag
vô hạn cũng bị resolver từ chối ở cảzone và plant.
Sau reset, mọi arm phải khớp fresh instance của chính arm đó.
Parity ngoài cửa sổ chỉ yêu cầu khi state/obs giống nhau hoặc trước preheat đầu
tiên. Sau preheat thật, A2 có PID state và trajectory khác A1 là bình thường;
không đòi bit-parity xuyên hai lịch sử khác nhau.

## Thí nghiệm và phạm vi kết luận

Roster bắt buộc từ `configs/benchmark_manifest.yaml`, suite dev_small:
train1/fairbanks_1; train2/denver_8; train4/phoenix_8; train5/atlanta_6;
train7/singapore_6 (tên đầy đủ `building_train_N`). A1+A2=10full episodes.
A0 thêm5episodes chỉ sau khi hoàn tất cặp bắt buộc và còn ngân sách.

Primary: mean(abs(total_reward/8640)), delta=A2−A1 (âm là tốt), từng ca,
worst regression và weighted comfort/cost/carbon. Không đặt ngưỡng gain tùy ý
sau khi thấy kết quả; báo cả absolute delta và relative%. Dùng cùng simulator,
source SHA, config và packages; không so bảng A cũ tại3dd6b3a với A mới.
Driver đặt registry riêng trong `artifacts/preheat/<prefix>/registry.csv` để
không làm bẩn tracked experiments/registry.csv giữa các ca; khôi phục global
runner config trong finally. Source SHA dùng assembly lấy từ driver.json đã pin,
không lấy lại HEAD rồi gán ngược cho run. Không commit giữa batch.
Driver freeze `frozen_numeric_sources` bằng bytes working tree và expected
`evaluator_bootstrap` trước launch. Mỗi receipt preheat bắt buộc
source_guard=before_after_sha256_v1, đúng bootstrap wrapper và đủ frozen source
hashes, gồm team/evaluate_preheat.py. Kiểm lại giữa jobs và cuối batch. Assembler
đòi `--preheat-driver` cho các key preheat, giữ legacy policies không đổi; không
chấp nhận receipt thiếu pin chỉ vì schema cũ được phép ở thí nghiệm khác.
Chạy từngscenario với A1/A2 liền nhau để ưu tiên cặp hoàn chỉnh khi hết budget.

Smoke kiểm tra wiring, unit fixtures chứng minh mục tiêu/plant action nhất quán.
CSV `timeseries.csv`, `reward_components.csv`, `ahu_log.csv` chỉ dùng offline.
Không suy ra per-zone occupancy hoặc heating-demand exact từ các CSV không có
field đó. Phân tích trước ca theo lịch công khai và công bố rule cửa sổ; không
nhận là chẩn đoán chính xác flag nếu chưa lưu flag. Sensor temperature có phase
delay, không gán delta cùng bước cho causal effect tức thì.

`CONTROL_GAIN_DEV_SMALL` chỉ khi đủ suite và mean A2<A1; vẫn báo mọi regression
và component tradeoff. Không tự động promote/submission nếu một ca bị bỏ hoặc
comfort xấu đáng kể. Không nhận generalization mới/Kaggle gain từ DEV-SMALL đã xem.
Kết quả âm hoặc chưa đủ suite phải giữ `NO_GAIN` / `INCONCLUSIVE`, không xóa run.

## Việc để người thực hiện quyết định

Tên helper private, cách bố trí fixture và cách vẽ chart do owner chọn; interface,
policy keys, roster, arm definitions và scope bên trên không thay trong phiên.
Không đóng gói Kaggle mới là yêu cầu bắt buộc của đợt này.

## Nguồn và trạng thái

Nguồn code nền: starter-kit `1fb75606d12e016463fbc63de704967c5b2bf9d5`, Apache-2.0;
code A từ lịch sử repo nhóm; B runner/scorer từ repo nhóm. LICENSE/NOTICE giữ nguyên.
Spec/plan này AI-assisted bởi Codex. Không gán tác giả/AI usage của A/C hoặc giờ công.
Implementation, tests mới, rollout mới và Kaggle: **NOT RUN** tại lúc lập kế hoạch.
