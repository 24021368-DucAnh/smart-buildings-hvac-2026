# Lộ trình học toàn bộ phần B

Đã tổ chức hồ sơ học trên Notion thành bảy chương và phụ lục source đầy đủ
của 19 module chính. Trang gốc là private draft theo mặc định của connector;
không tự chia sẻ hoặc ghi URL riêng vào public Git. Manifest local chứa liên
kết trang và hash source: artifacts/b-notion-learning-20261210/notion-export.json.

1. Bài toán HVAC, kiến thức vật lý/control/ML và bản đồ repo.
2. B01/B02: đơn vị, policy-visible data, normalization, benchmark/provenance.
3. B03: transition/schema, collector, building-disjoint split, quality và reuse.
4. B04: persistence/Ridge, 16 features, train-only scaling, đạo hàm và metrics.
5. Diagnostic: residual slices, action coverage, readback/floor, sensor phase.
6. Base benchmark và vai B trong kiểm chứng R04/R05, gates và audit.
7. Đóng góp/attribution, timeline, lộ trình đọc code, câu hỏi bảo vệ và giới hạn.

Mỗi phần có mục đóng góp thuộc vai B, phân biệt ownership và cá nhân trực tiếp viết/chạy/review; phần thiếu chứng cứ cá nhân vẫn cần user xác nhận.
Code được pin theo 106df1c, có mục đích module, bản đồ hàm/lớp và số dòng.
19/19 bản source được fetch lại và kiểm nguyên văn; 7/7 chương có mục đóng góp,
không bị truncation. Source/AST/hash kiểm tĩnh; không chạy module để học.

Phạm vi nguồn: source/docs/JSON nhỏ trong repo và unit receipt local có sẵn;
không đọc lại toàn bộ PDF FINAL v2.1 hoặc raw corpus/model, không tuyên bố phủ
nghiên cứu ngoài repo. Tables Ridge/base lấy từ B04_checks/DEV_SMALL_RESULTS.
Context7 được tra theo scikit-learn 1.6.1 nhưng phục vụ 1.7.1 gần nhất; chỉ
đối chiếu khái niệm. Ridge thực tế hiện thực NumPy trong forecast.py.

Không chạy test/training/simulator/install/Ollama/Kaggle trong lần này. R05 vẫn
PENDING, B05 vẫn OFF; code/controller giữ nguyên. Để học bằng Git, đọc
[data dictionary](../data_dictionary.md), [B03](../B03_PLAN.md),
[B04](../B04_PLAN.md), [diagnostic](../B04_DIAGNOSTICS.md),
[phương pháp](B_EXPERIMENT_METHOD.md) và [disclosure](../B_DELIVERY_CHECKS.json).
