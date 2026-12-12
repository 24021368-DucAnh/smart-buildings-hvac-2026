# Trạng thái hiện tại — 12/12/2026, R23 runtime M45

**KEEP_R04. M45 chỉ là bản nộp thăm dò, chưa promote.** Best score đã quan sát của R20 vẫn **0.00949**. M45 chưa có điểm Kaggle; mục tiêu0.00938 chưa đạt. M43 đã timeout.

## Đã làm và kiểm chứng

- Tăng tốc R23 bằng Numba cho hypothetical future, giữ first-stage plan/reference NumPy/SciPy gốc. Horizon12, samples32, iterations3, RNG và guards giữ nguyên; R04/controller mặc định không sửa.
- Full DEV-SMALL đã ghép và audit đủ10 arm,5ca×8640 bước, common frozen source `fd5e8b47235150617ed9f73770972521d0a1ae06`. Không gọi serial parent bị handoff là SUCCEEDED_FULL; giữ raw FAILED và lý do riêng.
- CPU controller gốc1500.953125s, fast700.953125s: **2.1413x**. 43.200 bước:0 wire/RNG/warm/checked-learner/applied mismatch. Đây là số đo original-first; có tối đa2 component độc lập, mỗi evaluator cấu hình1thread. Không phải runtime end-to-end/hidden Kaggle.
- Mean loss R04 **0.0113176054139** → M45 **0.0113078286519**, giảm **0.0863854%**, dưới minimum0.1%. Atlanta/Phoenix tăng total loss; Phoenix comfort delta+2.39946e-6 vượt gate gốc1e-6. Protocol tradeoff R23 đạt nhưng original strict comfort không đạt.
- 79 focused tests ở root/clone mới; review độc lập không Critical/Important. M44 bị loại vì rounding feedback, giữ receipt và payload có DO_NOT_SUBMIT; không dùng gain một ca để che identity failure.

## File và việc tiếp theo

[Full report](report/R23_RUNTIME_RESULTS_20261212.md) · [JSON/pins](report/R23_RUNTIME_RESULTS_20261212.json) · [Hướng dẫn competition/CPU](R23_RUNTIME_GUIDE.md).

Notebook competition: `team/submission/experimental/Team3_R23Fast_M45_20261212.ipynb`. Control SHA `b10f1a8f9dcb1218edf0f9bb2742d2979b87ebf5304444a65830b0f823a24067`. Source snapshot FD5; inference modules giữ nguyên sau validation, các sửa timeout nghiên cứu/tài liệu không phải control changes.

Người dùng có thể nộp M45 để đo phương pháp R23 đã tăng tốc. Chưa có bằng chứng M45 thắng R20 trên leaderboard hoặc chắc đạt hidden deadline. Không auto-submit, không merge main hoặc ký human release approval. Hiện không còn benchmark đang chạy.

Lịch sử trước mốc này ở DEVELOPMENT_LOG.md và Git snapshot fd5e8b4; trạng thái mới nhất dùng trang này và full report. Mã mới có Codex hỗ trợ; human hours unknown.
