# R05 experimental post-trim fan ranking

Codex lựa chọn bước thử tiếp theo sau yêu cầu user tiếp tục phát triển A/B/C.
R04 đã audit VERIFIED, meanloss0.011317605413919627, reference baseline cố định.
Không phải kết luận nhóm đã duyệt release hoặc R05 có gain.

Một can thiệp: R01/R04 dùng fan cost tại pressure grid trước trim để argmin và
so OFF; R05 tính pressure mới max(200,P*max(d)^2) từmọizone ở TỪNGcandidate
và dùngfan costtạiPnew trước argmin/OFFcomparison. Các conductance/coil/supply/
miss, weights1.9/30000, observer, occupancy, grid,waterplanner đều giữ nguyên.
Sau lựa chọn, áp dụngtrim cùng công thứcR04. Lựa chọncandidatekhác có thể đổi
SAT/recirc/OFF và trajectory; không cam kết comfort không đổi. Cóflag-offbitparityR04.

R05 subclass riêng, không sửa3R04sourcefiles, official/reward/lock/default.
Đối chứng mới: baselineR04 vsR05,5manifestcasesx8640,1worker/thread,1800sarm/
14400stotal,0retry; gate meanlossreduction>=0.1%,percase regression<=1e-7,
comfortincrease<=1e-6,guard0,source/inputpinsvalid; thêmgate rank_changed>0
ởít nhất1ca để chứng minh cơ chếR05 thực sự đổi lựa chọn. Trimactivation
riêng là kế thừaR04, không đủ chứng minh reranking. Không trộnrunR01/R04 cũ.
Không thay gate theo outcome. R05 NOT RUN, không gainclaim; user sẽ chạy.

A owns rank_trim.py + tests/test_r05_post_trim_ranking.py. B owns wrapper,
pairedrunner,tests; reuses existing strict core without editing originalrunner.
C owns optionalR05mode in milestonebuilder and separate researchpackager/tests/
guide; keepR04default. Runtime tests/install/benchmarks user-only, staticparsing
and packaging allowed. All unattributed authorship/hours UNKNOWN; AI assistance.
