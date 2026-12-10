> Cập nhật: R05 đã merge `main` tại `4480f1b`; user báo Kaggle đang chạy. [Bàn giao hiện tại và công cụ audit/report](HANDOFF_20261210.md). Phần chuẩn bị bên dưới được giữ làm lịch sử.

**Kết quả hiện tại:** [R05 đã audit VERIFIED, KEEP_R04](research/nmindui_20261209/R05_RESULTS.md): mean loss tăng0.0054196016%, Fairbanks/Denver vượt gate. Không promote R05. Các nhãn PENDING/đang chạy bên dưới là lịch sử trước khi nhận ZIP.

# Cập nhật: unit checks R05 đã đạt

User báo31passed,1skipped,14cảnh báo dependency cũ,2subtests passed trong4.89s.
[Biên bản](research/nmindui_20261209/R05_UNIT_CHECKS.json). Codex không chạy lại.
Lý do skipped chưa được cung cấp, không nhận test đó là đã đạt.
Các nhãn NOTRUN test bên dưới là trạng thái lịch sử lúc chuẩn bị.
**R05 benchmark/gateway/leaderboard vẫn chưa có kết quả.**

Bước hiện tại: dùng gói nghiên cứu R04/R05 đã gửi, CPU/InternetON, Dataset
r05-source.zip.bin của đúng gói; không dùng payloadR04. Chạyfull một lần rồi tải
r05-summary.json/r05-results.zip. Nếu muốn nộp theo mốc, M06 giữ cùngcontroller
M05, chỉ bổ sung ghi nhận unitchecks; CPU/InternetOFF và dữ liệucompetition.

---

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


## Gói mốc đã chuẩn bị

- Notebook nộp: `team/submission/Team3_R05_M05_20261210.ipynb`.
- Gói nghiên cứu local: `artifacts/kaggle-r05-cpu-20261210-01/kaggle-r05-cpu-delivery.zip`.
- Source payload của gói nghiên cứu: commit `e38b916721a05c2c69804b0f41968fd194171ce5`,
  SHA256 `2a98842da4610d740899e82c3bb2df8baa7761a328fc94baaa892bb26785be7e`.
- R05 controlhash `3f28137cc74ca5a94b3e2be0f8b11eddc5d86070e0a6130e0dda624c1759ad95`.

Các package chỉ được tạo/kiểm tĩnh; không có test hoặc gateway execution của
R05. Notebook nghiên cứu có thể yên lặng lâu trong một arm vì logdriverghi ra
file. R04lượtcũ mất khoảng2giờ44phút; không dùng thời gian này như cam kếtR05.
Chờtrạngtháikếtthúc và tải2fileR05, không nhấn chạy lặp vì ít output.
