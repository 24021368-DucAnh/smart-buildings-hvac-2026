# Bàn giao cho acc Codex thứ hai: review khoa học độc lập R04/R06

Mục đích: dùng góc nhìn mới để kiểm thuật toán và cách diễn giải bằng chứng, không lặp việc ghi log/audit kết quả mà acc chính đang làm. Có thể làm ngay khi Kaggle đang chạy. Không cần dataset, GPU, Ollama hoặc thêm quota Kaggle.

## Chuẩn bị checkout riêng
Dùng một clone/checkout RIÊNG và fetch nhánh codex/r06-component-guard từ repo nhóm. Không mở cùng thư mục đang có uncommitted changes của acc chính. Người nhận ghi `git rev-parse HEAD`, đọc AGENTS.md và prompt dưới đây. Không checkout/pull/reset trên workingtree của người khác; không cần quyền truy cập Notion của acc chính.

## Prompt copy sang chat mới

Bạn là reviewer độc lập cho dự án https://github.com/24021368-DucAnh/smart-buildings-hvac-2026, nhánh codex/r06-component-guard. R04/R06 đang chạy trên Kaggle từ payload numerical c5cdc333293d818c97002638b5f985ee52b4ca1f. Nhiệm vụ là review source và lập luận khoa học, không triển khai controller mới.

Quy tắc:
- Đọc AGENTS.md. Không chạy test/benchmark/install/inference/Ollama/Kaggle; không mở holdout. Không sửa controller,evaluator,runner,auditor,builder,dependencies hoặc artifact của trial đang chạy.
- Chỉ đọc source/docs/Git và tính toán minh họa bằng tay hoặc stdlib nếu cần. Không gọi các ví dụ synthetic là kết quả thực nghiệm.
- Không tự dùng thuật ngữ 'safe policy improvement','guaranteed comfort','MPC đầy đủ' cho R06 nếu chưa đủ giả thiết/chứng minh. Giữ attribution upstream/AI và phân biệt sourcebound receipts với userreported outputs.
- Ghi commit đang review. Có thể tạo hai file mới trong team/review/r06-second-account/ ở checkout riêng; không commit/push/merge hoặc cập nhật Notion trước khi người dùng acc này yêu cầu. Không viết vào file acc chính đang làm.

Đọc theo thứ tự:
1. team/research/nmindui_20261209/R04_RESULTS.md,R05_RESULTS.md,R06_RESEARCH.md.
2. team/report/A_R06_GUARD_WALKTHROUGH.md,C_R06_RESULTS_PLAYBOOK.md,B_R06_AUDIT_FAULT_MATRIX.md.
3. team/research/nmindui_20261209/nmindui_original.py,policy.py,pressure_trim.py,rank_trim.py,guarded_rank.py; chỉ các phần nối chuỗi và dispatch/plant cần thiết.
4. tests/test_r06_component_guard.py,test_r06_packaging.py và các evidence JSON của R06. Đọc official reward nếu cần hiểu objective,không dùng internals làm feature lúc inference.

Trả lời các câu hỏi:
A. Chứng minh trim giữ flow mọi zone cần giả thiết nào? Phân biệt algebra native,AHU floor/clipping và encodefloat32. Chỉ rõ giới hạn đã/ chưa kiểm.
B. i0 trong R06 có thực sự là winner R04 ở cùng controller state không? Xem native score,OFF/tie,flags/reset và grid/thermal path. Phân biệt i0 cùng trạng thái với một trajectory R04 độc lập.
C. Vì sao fan/chiller/coil/miss proxy dominance không kéo theo cumulative official loss giảm? Tìm nơi có model mismatch,plant coupling/lag,observer/online learning và normalization khác; dẫn đúng source. Không suy nhân quả từ aggregate R05.
D. Điều kiện lọc có thể làm R06 không đổi row ở miền nào? Phân loại tình huống kích hoạt/bị loại bằng logic; nếu chỉ là giả thuyết hãy ghi 'HYPOTHESIS',không khẳng định thực nghiệm.
E. Tài liệu/report có câu nào nói quá bằng chứng hoặc thiếu nguồn? Phân biệt quá trình base A/B ban đầu, kế thừa nmindui,đóng góp pressuretrim/guard và tooling; không tự gán tác giả người thật.
F. Đề xuất tối đa3 thử nghiệm SAU khi nhận fullR06: mỗi đề xuất phải có câu hỏi,đối chứng,metric,điều kiện bác bỏ,ngân sách và điều gì chỉ user/team mới quyết. Không tune theo climateID/năm ca đã xem hoặc thay acceptance threshold hậu nghiệm.

Đầu ra:
1. SECOND_REVIEW.md: findings theo Critical/Important/Minor,mỗi finding có file:dòng,bằng chứng,lý do,ảnh hưởng và sửa tối thiểu. Nếu không có bug chắc chắn thì nói rõ,không dựng lỗi để đủ số lượng. Tách 'BUG','MISSING_EVIDENCE','HYPOTHESIS'. Kèm bảng claim→evidence→limitation dùng cho báo cáo.
2. RESEARCH_QUESTIONS.md: tối đa3hypotheses có thể kiểm cùng2ví dụ tính tay mô tả đánh đổi/giới hạn. Có thể kèm pseudocode/testfixture đề xuất nhưng ghi NOT RUN. Không viết R07 hoặc sửa production.

Kết thúc bằng sourceSHA đã đọc,những việc không thực hiện và các câu hỏi cần acc chính trả lời. Người dùng sẽ gửi hai file về chat chính để phản biện/tích hợp; không tự kết luận promoteR06.

## Cách dùng kết quả
Acc chính tiếp tục nhận/audit realexport,log/Notion và quyết định theo7gate; acc thứ hai chỉ tạo review/hypotheses. Khi nhận file, đối chiếu từng finding với source/evidence trước sửa,không áp dụng mù. Không cần tài khoản này gửi tin nhắn cho teammate hoặc dùng cùng credentials.

## Câu hỏi nghiên cứu bổ sung sau literature review

Xem team/report/R06_DEVELOPMENT_DIRECTION_REVIEW.md,đặc biệt khâu plant nmindui_original.py:544–564. Hãy kiểm: với cùngstate và grid thực, các điều kiện R06 fan/chiller/coil/miss dominance có tự kéo theo want=coil/(water−supply),sharedpump pressure và boost transition không tăng hay không?

Ưu tiên một chứng minh có giả thiết rõ hoặc một witness reachable từ đúng dispatcher. Ví dụ plant-only12000W,water330,supply290→300 làm pressure5.895→10.480 CHƯA là witness: chưa biết hai row đồng thời reachable/qua guard. Không dùng ví dụ đó làm bằng chứng R06 lỗi. Nếu witness không tồn tại ở miền đang xét thì nói rõ và bác bỏ/narrow hypothesis; không thêm guard chỉ vì thiếu nó trong code. Chỉ review/math,không chạy benchmark/test hoặc viếtR07.

## Sufficientbound đã rút ra — 11/12/2026

Đọc report/R06_PLANT_MONOTONICITY_NOTE.md:ởcùng globalcomposition state,coil1<=coil0 vàsupply1<=supply0 từngzone đủ suy pressure1<=pressure0 vàkhông tạo newboostthreshold event. Reviewer kiểm proof/giảthiết trước;ưu tiên tìmwitness reachable ởmiềnít nhất một supply1>supply0. Chưa thêmguard,chưacóactualR06result. Không dùng sốscorehiển thịR04/R05đều0.00952 đểkhẳngđịnhrawscorebằngnhau.
