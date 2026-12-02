# Tiếp quản Member B — 02/12/2026, Asia/Saigon

Mục tiêu: đối chiếu snapshot bàn giao với Git và rà phần A mới bằng nguồn sẵn có.
Codex hỗ trợ rà source/tài liệu; không có xác nhận thay A/C hoặc giờ công cá nhân.

## Nguồn và kiểm tra thực hiện

- Đọc AGENTS.md, README.md, team/README.md, B08_HANDOFF.md,
  PROJECT_KNOWLEDGE.md, pyproject.toml và evidence B08 về plant/reproduction.
- `git rev-parse --show-toplevel`, `git status --short --branch`,
  `git worktree list`, `git ls-remote origin HEAD refs/heads/main
  refs/heads/feature/a-zone refs/heads/codex/b-stage1-audit-20261126`.
- Fetch explicit main và feature/a-zone; rà `git diff origin/main
  origin/feature/a-zone` và source bằng `git show`.
- Remote main: e5363a08fa76b47f1304bf28cb1f0701864051b6.
- Remote B và HEAD local: 386f13c1d39771c977717b060feba5c49cb8982b.
- Remote A: 67e550c46e9208883f4d2ccb65b4d8cfda134b0e.
- Ba ref khớp snapshot 02/12. Dòng local trong experiments/datasets.csv được giữ.
- ZIP B08 có tại máy; chưa giải nén/verify lại. Chưa tìm thấy bảy PDF FINAL v2.1
  trong các thư mục dự án/Downloads đã tìm; chưa đọc lại PDF trong phiên này.
- Ở lượt tiếp quản ban đầu chỉ rà tài liệu và Git. Kết quả chạy ở lượt
  tiếp theo được ghi bên dưới. Chưa chạy clean install hay kiểm tài khoản Kaggle.

## Chênh nhánh A

So với main, A có hai commit f043f06 và 67e550c, đổi đúng ba tệp:
MEMBER_A_LOG.md, policy/member_a_policy.py và policy/zone_controller.py.

Source có copy action, enabled/ctx flag, wrapper enable_a với đường gọi Base
khi tắt, reset trạng thái zone nối vào reset policy. Nhận định lịch sử thiếu
các cơ chế này không còn mô tả source mới; runtime vẫn cần kiểm độc lập.
A còn đổi đóng van/xả tích phân khi AHU OFF, chỉ nâng ngưỡng sưởi đón đầu,
kẹp lệnh và thêm tính trạng thái AHU từ action. Đây là thay đổi hành vi;
không gán score của V2 cho source mới.

Nhật ký A ghi 26/30 ca và các probe 20/320/460 bước. Đây là báo cáo của A,
chưa được đối chiếu raw receipt tại review này, chưa chứng minh full30.
Những diễn giải nguyên nhân dao động trong nhật ký cần evidence riêng;
không tự nâng thành kết luận nhân quả đã xác minh.

## Trạng thái và quyết định kế thừa

- B01 usable, còn physical plausibility/phase; B02 đủ Stage1 5/5 theo evidence
  đã lưu, chưa xác minh full30/generated20; B03 corpus và pilot đã có.
- B04 giữ Ridge offline; B05/B06 OFF. B07 đã chốt giữ ComposerV3 gốc;
  B08 đã có hồ sơ/source trên review, khác với bảng lịch cũ còn ghi chưa làm.
- B09 còn báo cáo/vấn đáp do thành viên tự xác nhận.
- G0 còn C đối chiếu ID/URL/artifact. G1 còn A/C xác nhận SHA, VAV/Base.
  G2 còn nhóm xác nhận OFF và quyết định Composer sau C review plant.
  G3 còn freeze release; holdout đóng, chưa freeze chính thức.
- V2 pin e2c9ae5ae73917d55e37964726393e22ceb8e040 vẫn là bản chính;
  pid_water là đối chứng/fallback; ComposerV3 gốc là ứng viên.

## Bước tiếp theo

A xác nhận hợp đồng khi cần bật/tắt module giữa episode và gửi receipt
gắn SHA cho các lượt đã ghi. C đối chiếu artifact/submission G0 và rà pressure
cap, pump, SAT guard theo B08. Dùng riêng các cờ A/B/C để chọn phép thử sau.

## Kiểm chứng độc lập A và đối chiếu receipt

- A `67e550c46e9208883f4d2ccb65b4d8cfda134b0e`, Base chính thức cùng blob với
  worktree B `386f13c`. Kiểm 288 dòng B03 theo thứ tự 288–575 cho từng ca
  `building_train_1/fairbanks_1` và `building_train_4/phoenix_8`.
- `python -m team_tools.audit_a_contract data/generated/trajectories/b03-corpus-20261123-02 --output artifacts/<new-receipt>.json`.
  Receipt local `a-contract-audit-20261202-v2.json`, 10,27 s wall và 9,84 s CPU.
  Ba hợp đồng đạt trên 576 quan sát. Reset của wrapper khớp byte với instance mới
  sau khi đã tích lũy state. `enable_a=False` lúc khởi tạo khớp PID-water và
  `ctx={"enable_a": False}` của ZoneController giữ action. Obs và action readonly
  giữ nguyên, các mảng đầu ra không alias và chỉ VAV continuous có thể đổi.
  Ca lạnh có 525 AHU-step ON và 627 OFF. Ca nóng có 379 ON và 1.349 OFF.
- Fixture bổ sung phát hiện sửa riêng `policy.enable_a=False` sau khởi tạo vẫn
  để ZoneController chạy. Dùng cờ constructor cho mỗi instance. Cần A chốt API
  nếu muốn bật/tắt giữa episode.
- Nhật ký A phiên 11–12 ghi 26/30 ca và các probe 20/320/460 bước.
  Chưa tìm thấy raw receipt tương ứng trong nguồn A đã đọc. Replay độc lập
  ở trên có phạm vi riêng và không tái chấm các lượt của A.
- C/B08: source ComposerV3, notebook, input replay 2/2 ca và hash summary/CSV
  của 10/10 lượt DEV-SMALL khớp receipt. Hai receipt vật lý cùng hash source,
  với probe áp suất Fairbanks bước 288, SAT Phoenix bước 363 và bơm bước 370.
- Hai notebook local đúng hash G0 nằm ở checkpoint Stage1 và bộ
  `artifacts/submission-checkpoints/20261126-a-stage1-e2c9ae5/`.
  Bản Safe trong `kaggle-trial-20261126-final` có hash khác. ID/URL và notebook
  trên tài khoản Kaggle tiếp tục chờ C đối chiếu.

## Ứng viên nghiên cứu A/B/C

- A: ghép ZoneController của A mới từ Git blob đã ghim. Nhận thay đổi reset,
  tắt van và xả tích phân khi AHU OFF, chỉ sưởi đón đầu.
- B: khi có người, cho AHU đang ở deadband nhận tối đa 0,40 K tín hiệu sưởi
  nếu cùng phòng thiếu ít nhất 4 K trong hai bước, có van reheat, trời lạnh hơn
  ngưỡng sưởi và không có phòng quá ngưỡng mát từ 1 K.
- C: cho thêm tối đa 240 Pa dưới mức PID trước trim trong AHU đang sưởi,
  khi cùng phòng thiếu nhiệt kéo dài và đã có lệnh bơm/áp nước và van reheat.
  Giữ trần sưởi gốc trong các trường hợp còn lại.
- Ba cờ mặc định tắt trong lớp nghiên cứu để khớp ComposerV3 gốc. Không sửa
  source của A, ComposerV3 B08 hay evaluator. A/C sở hữu phần điều khiển tương ứng.
  Codex hỗ trợ mã thử, kiểm hợp đồng và lập receipt. Giờ công người chưa xác nhận.
- Replay 288 bước/ca so từng cờ với bản gốc. A đổi 263 bước Fairbanks và 217
  Phoenix. C đổi action ở 4 bước Fairbanks và 0 Phoenix. B chưa đổi action
  trong cả hai cửa sổ. Replay 16,87 s wall, 16,45 s CPU, receipt local
  `team-hvac-action-ablation-20261202.json`.
- 13 test tập trung đạt, gồm cả lượt checkout sạch chưa có generated data,
  dùng lại Python 3.12.10 và dependencies đã cài. Lượt test 3,80 s,
  CPU chưa đo. Có cảnh báo deprecation từ thư viện.

## Pilot ngắn và quyết định

Chạy một worker với `python -m team_tools.pilot_team_hvac --output
artifacts/team-hvac-pilot-20261202-02`. Hai ca DEV đã khai báo, mỗi lượt 360 bước,
cùng evaluator, input, timestamp và occupancy giữa hai nhánh. Receipt có hash
source/input trước và sau từng cặp. Run bắt đầu 18:09:08 UTC+7. Lượt `-01` lỗi
đăng ký policy trước khi chạy mô phỏng. Lượt `-02` thoát mã 0.

| Ca | Loss gốc → ghép | Regret gốc → ghép | Energy cost | Carbon | Wall / CPU hai lượt |
| --- | --- | --- | --- | --- | --- |
| Fairbanks | 0,01131929 → 0,01106820 (−2,22%) | 0 → 0 | 7,24837 → 7,08775 | 13,12635 → 12,83502 | 81,31 / 73,81 s |
| Phoenix | 0,00269972 → 0,00282243 (+4,55%) | 1,58567 → 1,68102 | 0,08319 → 0,03034 | 0,01929 → 0,00698 | 105,02 / 101,44 s |

Fairbanks có 0 bước occupancy dương. C ghi tám lần nới trần, B không kích hoạt.
Phoenix có 73 bước occupancy dương. Cả hai bổ sung B/C không kích hoạt, do đó
regression trong phép ghép chỉ xuất hiện khi thay bộ VAV của A. Không cô lập
thay đổi nào trong bộ VAV gây ra phần regret tăng.

Để kiểm khả năng kích hoạt B, quét log B03 đã lưu bằng điều kiện đầu vào, rồi
chọn một đoạn 288 bước có tình huống phù hợp nhất và replay action gốc/biến thể B.
Ở Phoenix, đoạn từ index 3.196 có 20 AHU-step thật sự đổi lệnh chạy. Fairbanks
không có đoạn đủ điều kiện trong log đã quét. Đây là kiểm độ phủ của trigger
trên lịch sử PID-water, không đo utility sau can thiệp. Receipt local
`team-hvac-b-trigger-20261202.json`, 14,33 s wall và 13,91 s CPU.

Giữ ứng viên ở mức nghiên cứu. Ưu tiên tách A ở Phoenix để tìm nguồn regret
tăng, đo C ở đoạn lạnh có occupancy dương, và chọn ca cho B có trigger tự nhiên.
Kết quả hiện có chưa đủ chứng minh điểm cải thiện ổn định. Stage1 V2 vẫn là
bản chính và ComposerV3 gốc là mốc nghiên cứu. B05/B06 OFF, holdout đóng.

## Bóc tách A/B/C và thử sửa Phoenix

Thực hiện từ 18:55 đến 19:00 UTC+7 ngày 02/12. Dùng ComposerV3 B08 làm đối chứng
và A `67e550c` cho các biến thể VAV. Mỗi runner dùng một worker, stock simulator,
tracker và reward. A giữ nguyên thời điểm bắt đầu và đo 360 bước như pilot trước.
B/C chỉ đổi thời điểm khởi tạo trong bản sao cấu hình DEV, chạy 72 bước làm ấm
giống nhau trước khi bật treatment. Với B/C, hash của trace khởi động, danh sách
timestamp và occupancy của từng cặp khớp.

| A tại Phoenix, 360 bước, 73 bước có người | Loss | Regret | Cost | Carbon |
| --- | ---: | ---: | ---: | ---: |
| ComposerV3 gốc | 0,00269972 | 1,58567 | 0,08319 | 0,01929 |
| VAV mới của A | 0,00282243 | 1,68102 | 0,03034 | 0,00698 |
| A bỏ cả đóng van và xả PI khi AHU OFF | 0,00269972 | 1,58567 | 0,08319 | 0,01929 |
| A khôi phục ngưỡng làm mát đón đầu | 0,00282243 | 1,68102 | 0,03034 | 0,00698 |
| A giữ đóng van và tiếp tục cập nhật PI khi AHU OFF | **0,00266407** | **1,58583** | **0,03078** | **0,00705** |

Đối chiếu CSV từng bước cho thấy hai ablation đầu khớp đúng các dòng tương ứng
của pilot cũ. Khôi phục cả hai nhánh cũng khớp ComposerV3 gốc. Phần regret tăng
0,09534 tập trung ở sáng 20/11 giờ mô phỏng, hơn nửa trong giờ 07. Bản sửa
giữ van đóng và tiếp tục cập nhật PI lấy lại khoảng 99,8% phần regret tăng
trong khi giữ phần lớn mức tiết kiệm năng lượng. Loss giảm 5,61% so với A mới
và 1,32% so với ComposerV3 gốc. Kết quả chỉ áp dụng cửa sổ Phoenix đã dùng
để tìm regression. Fixture xác minh giữ ownership, obs/action readonly,
đóng lệnh VAV khi AHU OFF và reset PI.

**B riêng.** Replay log B03 Phoenix 06:40–08:15 ngày 01/12 giờ mô phỏng,
VAV 5 thiếu khoảng 4,46–4,86 K giữa hai đầu đoạn. 20/20 bước đổi AHU 1 và bơm
từ OFF sang ON. Pilot đầu kết thúc trước khoảng trigger. Pilot 96 bước
06:05–14:00 phủ đúng khoảng trigger với 96 bước có người, nhưng sau khi khởi
tạo lại simulator, B không kích hoạt. Hai nhánh khớp hash CSV reward và loss
0,03531891. Chưa đo tác động closed-loop khi B thật sự bật. Replay này không
thay thế trạng thái vật lý lịch sử. Receipt `team-hvac-b-trigger-details-20261202-v2.json`.

**C riêng.** Fairbanks ngày 12/01 giờ mô phỏng, 168 bước đo, 155 bước có người,
14 lần nới trần. Loss 0,13802642 → 0,13740971 (−0,45%), regret 22,03954 →
21,82826 (−0,96%), cost 16,24436 → 16,28738 (+0,26%), carbon 33,57922 →
33,65200 (+0,22%). Giữ nghiên cứu, chưa có dấu hiệu tăng điểm lớn.

Tái lập bằng `python -m team_tools.pilot_hvac_isolation A|B|C --output <new-output>`
và `python -m team_tools.pilot_hvac_followup A|B --output <new-output>`
(chọn một chữ cho mỗi lần). Receipt trong `artifacts/team-hvac-isolation-20261202-*`
và `artifacts/team-hvac-followup-20261202-*`. Các lượt A ablation 77,70 s wall /
75,02 s CPU, A sửa 26,33 / 25,63 s, B trước trigger 49,12 / 48,11 s, B đúng giờ
30,28 / 29,25 s, C 28,41 / 27,66 s. B replay chi tiết 5,05 / 4,94 s.
Lượt splice A đầu bị lỗi chọn nhầm nhánh nguồn, đã giữ receipt lỗi và chạy
lại `A-v2`. Lượt export B đầu lỗi kiểu NumPy khi ghi JSON, dùng `-v2` cho kết quả.
13 test có sẵn đạt. Codex hỗ trợ các ablation, runner và receipt. Không suy
giờ công thành viên hoặc áp kết quả vào bản phát hành.

Ảnh người dùng cung cấp ghi hạng 624, Public Score 0,04832. Các kết quả ngắn
hiện tại chưa đủ dùng lượt nộp tiếp theo. Về lịch Member B, B05 đúng mốc 02/12,
B07 dự kiến 03–05/12 và B08 đã có hồ sơ review. Việc còn mở gồm G1/G2/G3 và
chứng minh chuyển giao ở ca mới. Kaggle công bố hạn 15/01/2027, xem
https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview.
