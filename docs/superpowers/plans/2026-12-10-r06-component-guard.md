# Kế hoạch R06 cho A/B/C

1. B: ghi kết quả R05, giới hạn suy luận và literature map; khóa giả thuyết/gates trước chạy.
2. A: viết fixtures dominance/OFF/tie/reset trước implementation; tạo guarded_rank.py chỉ thay chọn row. Không đổi R04/R05.
3. B: evaluator/runner R04-R06, counters/gate component guard; tất cả test execution do user.
4. C: notebook Kaggle CPU và submission thử nghiệm riêng; pin source/hash/metadata, không tự submit.
5. A/B/C: user chạy tests trước full Kaggle; chỉ audit export đầy đủ, báo từng ca. Giữ R04 nếu không đạt toàn bộ gate.
6. B: cập nhật cùng Notion B, log/Git; không ghi test PASS khi chưa chạy. Nhánh codex/r06-component-guard giữ candidate chưa kiểm chứng.

Deliverables: tests/test_r06_component_guard.py, tests/test_r06_packaging.py; guarded_rank.py; evaluate_nmindui_r06.py; run_nmindui_r06.py; build_kaggle_r06_cpu.py; R06_KAGGLE_GUIDE.md; R06_RESEARCH.md. Runtime tests/benchmark NOT RUN. Không thay dữ liệu, model, reward, controller default hoặc source payload cũ.
