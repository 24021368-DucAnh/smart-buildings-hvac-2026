## Cách đọc các sơ đồ

Đây là sáu góc nhìn của cùng dự án, không phải sáu hệ thống đang chạy song song. Mỗi sơ đồ trả lời một câu hỏi. Nét đứt biểu thị quan sát/đối tượng được đánh giá theo chú thích từng sơ đồ; không tự hiểu mọi nét đứt là một module online. Ridge/B05 và R05 phải đọc đúng trạng thái đã kiểm.

## 1. Hệ thống điều khiển đang chạy

**Câu hỏi:** Policy nhìn thấy gì và B thu dữ liệu ở đâu?

```mermaid
flowchart LR
  subgraph ENV["Environment / simulator chính thức"]
    W["Weather và occupancy"] --> S["Trạng thái vật lý bên trong"]
    A["Áp action và tiến 300 giây"] --> S
    S --> O["Observation policy được phép thấy"]
    S --> R["Reward và component"]
  end
  O --> M["Metadata / units / field mapping"]
  M --> P["Một policy được chọn"]
  P --> V["Validate / encode action"]
  V --> A
  O -.-> L["B: collector / logger"]
  V -.-> L
  R -.-> L
  L --> D["Episode arrays + masks + receipt"]
```

Mũi tên liền là luồng vận hành; nét đứt là ghi nhận dữ liệu. Collector quan sát observation/action/reward, không có mũi tên latent state đi vào predictor. Một lần chạy chọn một policy, không phải A/R01/R04/R05 cùng ra lệnh.

**Phần B cần nắm:** chỉ ra input/output, metadata/provenance ở đâu và đoạn nào không được dùng như feature tương lai.

## 2. Tiến trình dự án và nguồn gốc controller

**Câu hỏi:** Base A/B có trước nmindui, vậy nhánh hiện tại nối thế nào?

```mermaid
flowchart TB
  KIT["Starter kit chính thức"] --> BASE["Tháng 11: base A / zone / PI / đón đầu"]
  KIT --> B["Tháng 11: B01-B04 data / ML / benchmark"]
  NM["nmindui V2: heat-balance controller"] --> R01["09/12: R01 reset adaptation"]
  R01 --> R04["10/12: R04 trim giữ modeled flow"]
  R04 --> R05["R05: rank fan cost sau trim"]
  R05 --> DEC["Đối chứng: KEEP_R04"]
  B --> RIDGE["Ridge offline - B05 OFF"]
  B --> AUDIT["Benchmark / audit / report"]
  BASE -.-> AUDIT
  R04 -.-> AUDIT
  R05 -.-> AUDIT
```

Mũi tên từ controller đến audit là đối tượng được đo, không nói code A hoặc Ridge đã nhập vào R01. R05 có implementation và thí nghiệm, nhưng không được nâng thành mặc định vì không qua gate.

**Phần B cần nắm:** chỉ ra input/output, metadata/provenance ở đâu và đoạn nào không được dùng như feature tương lai.

## 3. Dữ liệu B03 tới model B04

**Câu hỏi:** Ở đâu được fit và ở đâu chỉ đánh giá?

```mermaid
flowchart LR
  EP["6 episodes từ pid_water"] --> VAL["Schema / hashes / chronology / masks"]
  VAL --> MAP["Metadata map từng zone và AHU"]
  MAP --> F["16 causal features + sensor delta label"]
  F --> TR["Train buildings 1 / 2 / 4"]
  F --> VA["Validation buildings 5 / 7"]
  F --> GE["Generated0500: development đã xem"]
  TR --> SC["Fit mean/std train-only"]
  SC --> MOD["Fit Ridge alpha=1"]
  MOD --> FIX["Đóng băng model + scaler + hashes"]
  FIX --> MET["Predict / MAE / RMSE / bias"]
  VA --> MET
  GE --> MET
  PER["Persistence: delta=0"] --> MET
  MET --> DIA["Residual / action / phase diagnostics"]
  DIA --> OFF["Keep Ridge offline; B05 OFF"]
```

Feature/label cùng nằm trong dataset để training, nhưng y tương lai không vào X. Validation/generated không fit scaler hoặc model. Generated này không phải holdout chưa nhìn.

**Phần B cần nắm:** chỉ ra input/output, metadata/provenance ở đâu và đoạn nào không được dùng như feature tương lai.

## 4. Một transition đúng thời gian

**Câu hỏi:** Vì sao có T+1 observations nhưng chỉ T actions?

```mermaid
sequenceDiagram
  participant C as Collector
  participant P as Policy
  participant E as Environment
  participant B as TransitionBuffer
  C->>E: reset
  E-->>C: obs[0], timestamp, validity
  C->>B: lưu state đầu
  loop t = 0 đến T-1
    C->>P: obs[t].copy()
    P-->>C: action[t]
    C->>C: validate action
    C->>E: step(action[t])
    E-->>C: obs[t+1], reward, flags, timestamp
    C->>C: kiểm dt 300s, finite, units
    C->>B: append action[t], obs[t+1], validity
  end
  B-->>C: arrays: T+1 states, T actions, T targets
```

API chronology không bị dịch để bù sensor phase. Sensor sau step có thể phản ánh pre-solve physical state; label vẫn là policy-visible sensor delta, không lấy latent grid thay vào.

**Phần B cần nắm:** chỉ ra input/output, metadata/provenance ở đâu và đoạn nào không được dùng như feature tương lai.

## 5. R04 và R05 khác tại vị trí nào?

**Câu hỏi:** Điều chỉnh cost trước hay sau bước chọn plan?

```mermaid
flowchart TB
  G["Grid pressure / SAT / recirc và thermal terms kế thừa"]
  G --> A["R04: fan cost tại pressure gốc"]
  G --> B["R05: tính pressure sau trim cho từng row"]
  A --> C["Argmin và so OFF"]
  C --> D["Trim plan thắng bằng R04"]
  B --> E["Fan cost tại pressure sau trim"]
  E --> F["Argmin và so OFF"]
  F --> H["Trim plan thắng bằng cùng công thức R04"]
  D --> I["Plant logic / action encoding kế thừa"]
  H --> I
  I --> J["Trajectory thực tế có thể khác"]
  J --> K["Đo reward thật - không suy từ proxy"]
```

R05 sửa fan term, không học lại observer hoặc thermal model. Đổi row thắng vẫn có thể đổi SAT/recirc/OFF và trajectory. Trim nhiều hơn không bảo đảm meter cost hoặc total loss thấp hơn.

**Phần B cần nắm:** chỉ ra input/output, metadata/provenance ở đâu và đoạn nào không được dùng như feature tương lai.

## 6. Từ export Kaggle tới quyết định

**Câu hỏi:** VERIFIED có đồng nghĩa cải thiện hoặc release không?

```mermaid
flowchart TB
  PK["Trusted local package: manifest / notebook / source ZIP"] --> PIN["Kiểm source / input / runtime pins"]
  ZIP["ZIP export: 10 arms / receipts / CSV / diagnostics"] --> PIN
  PIN --> COMPLETE{"Đủ và hợp lệ?"}
  COMPLETE -->|Không| INC["INCONCLUSIVE; không suite mean"]
  COMPLETE -->|Có| ASM["Strict assembly + reward metrics"]
  ASM --> VER["VERIFIED evidence"]
  VER --> GATE{"Đạt cả 6 gates?"}
  GATE -->|Không| KEEP["KEEP_R04"]
  GATE -->|Có| REVIEW["ELIGIBLE_FOR_REVIEW"]
  REVIEW --> HUMAN["Gateway / leaderboard / human release: bước riêng"]
  KEEP --> DOC["Giữ baseline, báo cáo kết quả âm"]
  INC --> DOC
```

Guard đã bound được xử lý trước và có thể dẫn tới disposition giữ R04 mà không có mean đầy đủ. Trial vừa nhận đủ raw evidence, nhưng mean/regression gates không đạt: VERIFIED + KEEP_R04.

**Phần B cần nắm:** chỉ ra input/output, metadata/provenance ở đâu và đoạn nào không được dùng như feature tương lai.

## Cập nhật về sau

Khi code, protocol hoặc kết quả thay đổi, cập nhật sơ đồ bị ảnh hưởng cùng nhật ký và source/evidence. Không tự biến đường nghiên cứu thành module online. Chốt timestamp/source của lần cập nhật; giữ kết quả cũ như lịch sử. R05 vừa audit có quyết định KEEP_R04, không đổi controller mặc định.

## Nguồn

[Code B và contract](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/106df1c/team_tools) · [B04 diagnostic](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/106df1c/team/B04_DIAGNOSTICS.md) · [R04/R05 algorithm](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/106df1c/team/report/A_ALGORITHM_EXPLANATION.md).
