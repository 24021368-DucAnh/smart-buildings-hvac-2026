# R23Fast M45 — runtime, numerical identity và chất lượng

**VERIFIED_FULL_SUITE_ASSEMBLY — KEEP_R04.** Đủ 10 arm, 5 ca × 8.640 bước, source `fd5e8b47235150617ed9f73770972521d0a1ae06`. Không có điểm hoặc hidden runtime pass M45.

CPU controller gốc/fast: **1500,953125 / 700,953125 giây**, nhanh **2,1413x** (original-first trong cùng tiến trình). Max get_action wall quan sát 115,5ms. Tất cả 43.200 bước khớp wire action, RNG, warm profiles, sáu learner arrays được nêu và latest applied tuple; không tuyên bố mọi thuộc tính Python/counter đều bit-identical hoặc mọi hidden input sẽ giống.

Mean loss **0,011317605414 → 0,011307828652**, giảm **0,0863854%**. Chưa đạt minimum-gain 0,1%; total-loss gate thất bại ở Atlanta/Phoenix. Phoenix còn vượt comfort gate gốc 1e-6. Protocol bounded tradeoff R23 đạt, nhưng không thay thế kết quả strict cũ. **Không promote. M45 chỉ là bản để nộp thăm dò cho phương pháp R23 đã tăng tốc.**

| Ca | R04 loss | R23Fast loss | Δ total loss | Δ weighted comfort | Comfort gate gốc | CPU speedup |
|---|---:|---:|---:|---:|---|---:|
| fairbanks_1 | 0.0423486840 | 0.0422989092 | -4.977e-05 | -3.205e-05 | PASS | 2.11x |
| denver_8 | 0.0036570075 | 0.0036556594 | -1.348e-06 | +2.090e-07 | PASS | 2.15x |
| phoenix_8 | 0.0011926619 | 0.0011938289 | +1.167e-06 | +2.399e-06 | FAIL | 2.16x |
| atlanta_6 | 0.0040225501 | 0.0040236269 | +1.077e-06 | +3.828e-07 | PASS | 2.13x |
| singapore_6 | 0.0053671235 | 0.0053671189 | -4.535e-09 | +1.326e-08 | PASS | 2.14x |

Fairbanks và Denver tốt hơn; Singapore gần như không đổi. Ở Phoenix, comfort tăng 2,399e-6 lấn phần cost/carbon giảm. Ở Atlanta, cả comfort, cost và carbon đều tăng. Đây là chất lượng của R23 gốc được giữ lại trong bản fast, không phải một control regression do compiler trong năm ca đã kiểm. Cơ chế động học gây các hồi quy này chưa được xác định riêng; không tự suy từ cost proxy hoặc thay gate sau kết quả.

Các giá trị tuyệt đối khác portable R23 two-case lịch sử trên môi trường trước. Không lấy chúng làm cặp đối chứng hiện tại hoặc khẳng định đã xác minh mọi nguồn sai khác giữa hai lượt. Kết luận hiện tại dựa trên common frozen source/input/environment và original R23 shadow trong chính các lượt này.

## Vì sao có M44 rồi M45?

Profile gốc chỉ ra Gaussian comfort và nhiều phép toán/mảng nhỏ trong rollout.
M44 gộp rollout explicit-mode vào Numba, giữ nguyên horizon12, samples32,
iterations3 và guard/RNG. Trong cặp Fairbanks đủ8640 bước, loss giảm0.1318774%
so với R04 và comfort tốt hơn; CPU controller336.77/106.09s. Tuy nhiên action
khác3907 bước, RNG khác7663 bước. **Không nộp M44.** Không có mean năm ca;
Denver bị dừng có chủ đích sau phát hiện này, không phải kết quả control thất bại.
[Receipt thất bại](R23_RUNTIME_M44_FAILED_PARITY_20261212.json) giữ nguyên.

Trace bắt wire drift đầu tiên ở683 (5.82e-11), khi physical-plan rounding đã
đi vào trạng thái nhận dạng. Wire float32 giống nhau không đủ để kết luận
learner dùng cùng plan float64. M45 tái tạo first-stage plan/temperature bằng
NumPy gốc và giữ reference/AUTO SciPy gốc; chỉ future trajectory dùng kernel.
Fused cost/terminal vẫn có thể lệch bit cuối, nên không suy identity chỉ từ
công thức hoặc unit tolerance. Đây là sửa thực thi, không đổi objective CEM.

```mermaid
flowchart LR
    O[Observation] --> L[Online learner / targets]
    L --> R[Original reference rollout]
    L --> C[CEM candidate profiles]
    C --> F[NumPy original first stage]
    C --> J[Numba hypothetical future]
    F --> G[Original guards / scoring]
    J --> G
    R --> G
    G --> S[Select first plan]
    F --> S
    G --> E[Elite update, at most 3 iterations]
    E --> C
    S --> T[R04 flow-preserving trim]
    T --> W[Normalize float32 action]
    T --> H[Physical plan history]
    H --> L
```

Sơ đồ cho nhánh MPC active. Startup/inactive vẫn đi theo R04 kế thừa.
Chỉ physical plan được chọn đi vào history; future states của Numba không
advance learner thật. Nhánh history giải thích vì sao phải giữ first-stage
NumPy thay vì chỉ so wire action với một tolerance nhỏ.

## Bằng chứng đã có trước full

- 79 focused tests, cả root và clone mới không có artifacts/venv cục bộ.
- 4 regression mới RED→GREEN cho physical-plan/reference identity.
- Replay Fairbanks2016:0 action/RNG mismatch; CPU38.375/19.015625s, khoảng2.02x.
  Đây là diagnostic, không phải full control score.
- Review độc lập kernel, fix, integration và package: không Critical/Important.
- Manifest competition và CPU đều bind source trên; notebook competition
  không chứa original-controller shadow. Kernel compile trước serving,
  không fastmath, thread parallelism, disk cache hoặc reduced search budget.

Xem [software receipt](R23_RUNTIME_SOFTWARE_CHECKS_20261212.json) và
[replay receipt](R23_RUNTIME_M45_REPLAY_2016.json).

## Phương pháp full đã xác minh

Năm ca DEV-SMALL đã khai báo × R04/R23Fast ×8640 bước, một worker/thread
trong mỗi component. Sau cặp Fairbanks đo một worker, bốn ca còn lại chạy tối
đa hai component độc lập đồng thời để rút elapsed time. Protocol đã ghi trước
trong JSON `R23_RUNTIME_COMPONENT_PROTOCOL_20261212.json`: shadow cap3600s/arm,
5400s/component, outer10800s, không automatic retry. Đây là giới hạn research
có thêm original shadow, không thay giới hạn Kaggle hoặc gate chất lượng.
Serial parent được dừng có chủ đích sau Fairbanks, raw status FAILED giữ nguyên;
Denver baseline đang dang dở lúc handoff không có score và không được dùng.
Gộp đúng10 arm bằng `assemble_benchmark` sẵn có, thêm `_verified_arm` của R23:
cùng source/input/environment, không rewrite receipt hoặc gọi là một driver
SUCCEEDED_FULL chạy liền mạch. Original R23 shadow nhận cùng observations với fast;
chỉ action fast đến simulator. Mỗi bước so wire actions, RNG, warm profiles,
gain/coupling/noise/load/mass/last_flow và tuple applied mới nhất. Không so mọi
diagnostic counter hoặc tuyên bố toàn bộ Python object bit-identical.

Wall và CPU controller đo riêng; original luôn chạy trước fast trong shadow,
nên tỷ số có bias thứ tự/cache. Whole-arm wall/CPU có cả simulator, setup và
shadow, không là runtime notebook competition. Không suy hidden deadline từ
public gateway hoặc nhân đơn giản một ca với30.

Giữ cả gate comfort gốc (delta≤1e-6/ca) và protocol tradeoff R23 ghi riêng.
Không đổi gate lịch sử để promote bản không đạt. Chỉ chốt mean khi đủ10 arm,
đúng membership/source/input và tất cả artifact verify. Goal0.00938 chưa đạt;
best score đã quan sát của R20 vẫn0.00949, R23/M43 timeout không có điểm.

## Phạm vi đóng góp

B: profile, phản ví dụ sai số/feedback, phép kiểm identity và score/comfort,
giữ receipt thất bại và source attribution. C: gói versioned có source hash,
startup compilation và hướng dẫn manual submission. A: xác nhận phương trình
rollout/physical-plan guard; không thay VAV/controller mặc định trong mốc này.
Mã runtime/tests/tooling và tài liệu có Codex hỗ trợ; human hours unknown.
Không nhận phát minh MPC, CEM, Numba hoặc code nmindui/starter kit.
