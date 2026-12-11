# R06 plant witness: phân tích và verifier độc lập

Goal: tìm một dispatcher-level case qua actualR06guard và tăng pump/boost mà giữ frozencontroller/payload;không simulator/benchmark/training.

- Dựng analyticcandidate11zones:1reheat+10cooling,mixedtemperature cho r.25=285,r.7=286.5;full360grid giữ nguyên. Các state/thermal inputs phải dùng chung R04/R06.
- Viết tests/test_r06_plant_witness.py trước verifier;tests execution do user,NOT RUN. Không chạy controller/inference/test tự động theo AGENTS.
- Implement team_tools/verify_r06_plant_witness.py chỉ gọi actual _dispatch bằng usercommand;sourcepins frozen5module;tracer chỉ đọc/copy arrays và gọi nguyên _rank_candidates.
- Kiểm actualR04plan khớp nativewinner trước guard,R06thựcchọn rowkhác,đủ componentguard từngzone;composeplant theo exactsourceformula,cùngW/k/history cho p vàindicator vượtngưỡngboost. Không tựchọn mộteligible row chưa thắng.
- Receipt FOUND_DISPATCHER_LEVEL hoặc NOT_CONFIRMED,không claim entirecontrollerhistory/scenario reachability. Lưu360row table,casesource/runtime vàinputparams ởoutputmới. Không dùng receipt này nhưreward/meter/leaderboard.
- Scalar algebra record được tính bằngstdlib;actualverifier/tests NOT RUN,chuẩn bị lệnh user. Review staticđộc lập trướcpush,Notion/log giữscope rõ. Không thay controller hay notebook.

Decision: actualruntimeverification giữmanual-run rule. Các trạngthái constructed broadbands/gains/load hợp lệ cho _dispatch nhưng chưa chứngminh xuất phát từ _targets/observer trên realepisode. Nếu test bác candidate,giữ NOT_CONFIRMED vàđiều tra float/gridselection;không sửaguard để tạo witness.
