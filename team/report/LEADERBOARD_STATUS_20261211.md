# Điểm Kaggle user gửi — 11/12/2026

Status: USER_REPORTED_SCORED. User gửi năm link notebook version và UI excerpt Succeeded/điểm. Web reader đã thử cả5link nhưng không đọc được; chưa xác thực code của các uploadedversion,exactscore hoặc leaderboard split độc lập. Public evidence bỏ thông tin tài khoản; rawlinks giữ local/private Notion. Không gọi đây là finalprivate leaderboard.

| Entry | Version user báo | Điểm hiển thị |
| --- | --- | ---: |
| R01 | 2 | 0.00953 |
| R04_M01 | 2 | 0.00952 |
| R04_M04 | 2 | 0.00952 |
| R05_M05 | 2 | 0.00952 |
| R05_M06 | 1 | 0.00952 |

Chênh giữa sốhiển thịR01 vàR04 là0.00001,giảm khoảng0.10493% tính từ chính sốhiển thị. Không dùng phép tính này như exactgain vì chưa có scoređầyđủ precision hoặc xác nhận uploadedcode. R04/R05 cùng hiển thị0.00952 không chứng minh rawscore bằngnhau vàkhông chứng minh R05 tăngđiểm thêm.

Manifest local cho thấy R04_M01 vàM04 cùng controlSHA00b5286ab45d75d1660f14bde9698920aca121fccaacfcbfa770d5002cd7e687. R05_M05/M06 cùng controlSHA3f28137cc74ca5a94b3e2be0f8b11eddc5d86070e0a6130e0dda624c1759ad95. Đây là identity của file chuẩn bị local,không tự bind các uploadedversion. Vì thế nămentry chưa phải nămthuậttoán khácnhau.

R05 vẫn KEEP_R04 trong DEV-SMALL đã audit:meanloss xấu hơn0.0054196016% và2case vượt gate. Điểm hiển thị bằngnhau không thay acceptancegate hoặc đảo quyếtđịnh đó. R04 giữbaseline;R06 chưa cókếtquả.

User báo R04/R06 đã chạy7000s. R05 trước đó elapsedsetup+run8484.83s,R04 trước9829.97s;budgetdriver14400s,1800s/arm. Các số này là tham khảo lịch sử/trần,không suy sốarm đãxong hoặc ETA chính xác. Không dừng/chạy lại nếu chưa có evidence fail. Chỉ rawexport mới chốt đủarms/gates.

Đã chuẩn bị công cụaudit/report có unituserreported;chờr06-summary.json vàr06-results.zip. Không cần nộp lại notebook chỉ thay metadata/docs.
