# R05 — candidate mới, chưa có kết quả

R04 đã audit VERIFIED: meanlossgiảm0.1213676536% soR01. GiữM04làm bảnổnđịnh.
R05chỉ thay fanpressure dùng xếp hạng candidate/OFF sang giá trị sau trim,
để tránh xếp hạng ở một pressure nhưng thực thi ởpressurekhác. Lựa chọn mới
có thể đổi SAT/recirc/OFF và trajectory; không cam kết cải thiện reward.

## A/B/C đã chuẩn bị

- A: rank_trim.py, flagoffparityR04, tests ranking/OFF/thermal/action/reset.
- B: wrapper+run_nmindui_r05.py, tái dùng core strict, pinmodulesmới, KEEP_R04,
  gatebổ sung rank_changed>0; không sửa runnerR04 hoặc scorer.
- C: tùy chọn --policy r05 cho notebook nộp, builder nghiên cứu riêng và guide.
  Mặc địnhR04giữnguyêncontrolhash; R05khôngthừa hưởngclaimgain0.121%.

## User chạy kiểm tra nhỏ trước

Từ rootrepo, với Python3.12 đã có dependencies:

```powershell
python -B -m pytest -q -p no:cacheprovider tests/test_r05_post_trim_ranking.py tests/test_nmindui_r05_runner.py tests/test_r05_packaging.py tests/test_r04_milestone_notebook.py
```

Chỉunitchecks/fixtures, không evaluator benchmark. Tất cả test R05 **NOT RUN**
lúc chuẩn bị. Nếu lỗi, gửi traceback/log, chưa mở lượt đối chứng dài.

Sau test: chọn file nộp M05 nếu muốn thử leaderboard theo mốc (CPU/InternetOFF,
gắn dữ liệu competition, tựSave&RunAll/Submit). M05làexperimental, chưađượckiểm
Kaggle runtime/leaderboard; M04vẫn là candidate đã có bằng chứng DEV-SMALL.

Để kiểm contributionR05 cần **gói nghiên cứu R04/R05 riêng**, không dùng lại
sourcepayload/summaryR04cũ. [Hướng dẫn](R05_KAGGLE_GUIDE.md) ·
[Protocol](R05_EXPERIMENT_GUIDE.md). InternetONchỉsetupresearch. User chạy khi
chủđộng, giữgatesđãchốtvà tải r05-summary.json/r05-results.zip. Khôngautotuning,
retryhoặc ghép baselinecũ khácsnapshot; chưa cần Ollama/GPU.

Full5ca×2×8640,1worker/thread,1800sarm/14400stotal,0retry; đủ10armmới cómean.
Gate gain>=0.1%soR04,case regression<=1e-7,comfortincrease<=1e-6,guard0,
source/inputvalid,trimactivationvàrank_changed>0. Fail=>KEEP_R04; missing=>
INCONCLUSIVE. Sundaypreflight288khôngđủ kết luậnR05no-op cả30ngày.

Không chạy auditor R04 cũ lên R05: nó cố định payloadv2R04 và sẽ từ chối.
Gửi outputR05để review bằng workflow/provenance mới, không suy humanrelease
hoặc leaderboard từ loss development. Không thay đổi controllerdefault.
