# Báo cáo tiến độ cá nhân — Thành viên C

Thành viên C phụ trách khảo sát và cải tiến điều khiển AHU/HWS, tích hợp các module và chuẩn bị bài nộp Kaggle. Báo cáo ghi lại kiến thức đã tìm hiểu, công việc đã làm, kết quả thử nghiệm và lý do chọn hướng tiếp theo.

## Nội dung chuyên môn đã tìm hiểu

- PID và anti-windup: Bộ điều khiển dùng sai lệch nhiệt độ, sai lệch tích lũy và mức thay đổi sai lệch để tính lệnh. Giới hạn phần tích phân giúp hạn chế tích lũy quá mức khi thiết bị đã đạt giới hạn điều khiển.

- Water reset trong `pid_water`: Nhiệt độ nước nóng được điều chỉnh theo nhu cầu sưởi. Cơ chế này giúp hệ thống điều chỉnh mức cấp nhiệt theo trạng thái các phòng. Khi cải tiến phần C, cần đối chiếu với water reset đã có trong Base để xác định thay đổi thực sự của mình.

- Luồng điều khiển: Policy đọc cảm biến trong `obs`, dùng metadata để tìm đúng vị trí của từng thiết bị rồi trả về `action`. Các mức đặt liên tục được chuẩn hóa trong `[-1, 1]`, còn lệnh bật/tắt dùng `{0, 1}`. Số thiết bị và vị trí lệnh được đọc theo metadata của từng tòa nhà.

- Cơ sở dùng `pid_water`: Theo quyết định của nhóm, sử dụng bộ điều khiển chính thức này làm nền phát triển. Mã nguồn sẵn có giúp đọc được cơ chế điều khiển và tái chạy để đối chiếu các thay đổi của phần C. Việc lựa chọn module cải tiến sẽ dựa trên thử nghiệm theo cặp cùng điều kiện.

Nguồn tìm hiểu là `smart_buildings/baselines/pid.py`, `smart_buildings/baselines/pid_plus.py`, `smart_buildings/baselines/transfer_policy.py` và `smart_buildings/evaluate.py` trong repo nhóm.

## Ngày 22/11/2026 — Thiết lập môi trường và chạy thử simulator

Chạy `pid_water` trên kịch bản `building_train_1/fairbanks_1` trong 288 bước để kiểm tra chương trình trên máy Mac. Phiên bản mã nguồn dùng cho lượt chạy là `78d8b62`.

VERIFIED: Hoàn thành 288/288 bước trong 27,53 giây. Kịch bản có 4 AHU và 39 zone.

Chương trình khởi tạo và chạy được trên máy cá nhân. Chạy ngắn giúp phát hiện lỗi kết nối giữa policy và simulator; kết quả điều khiển cần được đánh giá bằng các lượt đủ 8.640 bước.

Quyết định: Tiếp tục kiểm tra một kịch bản đầy đủ và lưu kết quả để đối chiếu ở những lần thử sau.

## Kết quả chạy đầy đủ đã ghi nhận

Ngày thực hiện lượt chạy chưa được xác định từ hồ sơ hiện có.

Chạy `pid_water` đủ 8.640 bước trên `building_train_1/fairbanks_1`, sau đó kiểm tra kết quả và tính loss bằng `score_leaderboard.py`.

VERIFIED: Tổng reward là −2.607,41279; loss của kịch bản là 0,30178.

Đã chạy và chấm được một kịch bản đầy đủ. Hồ sơ lượt này còn thiếu SHA mã nguồn, cần đối chiếu lại trước khi dùng làm mốc so sánh cải tiến.

Quyết định: Giữ kết quả làm bằng chứng chạy thử ban đầu. Các kết luận lựa chọn thuật toán sẽ dựa trên các cặp chạy có cùng phiên bản Base, cấu hình và độ dài episode.

Kết quả chi tiết được lưu tại `results/c01_full/building_train_1/fairbanks_1/pid_water/summary.json`.

## Ngày 30/11/2026 — Đồng bộ mã nguồn và kiểm tra nền kỹ thuật

Đồng bộ nhánh C với mã nguồn chung của nhóm, kiểm tra môi trường Python và chạy bộ kiểm thử trước khi phát triển thuật toán. Nhánh làm việc là `feature/c-safe-baseline`, cập nhật từ `e2c9ae5` lên `e5363a0`.

Môi trường có Python 3.12.16 trên ARM64 và các dependency tương thích, nhưng còn thiếu công cụ chạy test. Đã cài `pytest 9.1.1` theo `uv.lock` để sử dụng cùng phiên bản kiểm thử của dự án.

198 test và 34 subtest đạt khi chạy tự động trên nhánh C, có 14 cảnh báo từ dependency. Test còn lại về nhận diện thay đổi mã nguồn trong Git được người thực hiện tự chạy và xác nhận đạt. Kiểm tra dependency sau cài đặt tiếp tục đạt.

Mã nguồn và môi trường làm việc đã sẵn sàng cho các bước tiếp theo. Bộ kiểm thử giúp kiểm tra hành vi của các công cụ hiện có trước khi thêm thay đổi của C.

Quyết định: Hoàn thành Task 1 về môi trường và khả năng tái chạy. Tiếp theo là đối chiếu hồ sơ Safe trên Kaggle và phối hợp với A/B hoàn thiện Common Base Lock trước khi triển khai thuật toán C.

Các log kiểm thử và thông tin phiên bản được lưu riêng trong bộ bằng chứng local. Kết quả test cuối được ghi nhận theo xác nhận của thành viên C trong phiên làm việc.

## Ngày 30/11/2026 — Xác minh bản Safe trên Kaggle

Đối chiếu bài nộp Safe của nhóm với bảng Submissions, mở đúng Version 2 và tải notebook để kiểm tra mã nguồn cùng cấu hình chạy.

VERIFIED: Bài nộp `Team3 Safe PID-water 20261126`, Version 2, được gửi ngày 26/11/2026 lúc 13:57:09 giờ Việt Nam, có trạng thái `Succeeded` và Public Score 0,07414. Policy sử dụng `PIDWaterResetPolicy`, chạy CPU và tắt Internet theo metadata của V2. Trang version hiển thị thời gian chạy notebook 12 phút 41 giây.

Notebook khai báo nguồn nhóm tại `a6bd1a0`, có Apache-2.0 cùng LICENSE/NOTICE. Đã kiểm tra hash các khối mã PID và so nội dung với source Git, có tính đến khác biệt ký tự xuống dòng Windows/Mac. Đã lưu file V2 tải từ Kaggle và SHA256 để nhận diện đúng bản.

Bản Safe đã được hệ thống Kaggle chấm thành công và có thể dùng làm mốc quay về khi thử các bản cải tiến. Việc giữ đúng version và source giúp đối chiếu kết quả giữa các lần nộp.

Quyết định: Giữ Safe V2 làm bản dự phòng, tiếp tục dùng Candidate riêng cho các thử nghiệm được nhóm thống nhất. Hồ sơ C02 còn cần bổ sung Submission ID và thời gian chấm hidden nếu truy xuất được, sau đó trình người phụ trách xác nhận G0. Các thông tin về thời gian chạy notebook được ghi đúng phạm vi đo.

[Safe PID-water V2 đã đối chiếu](https://www.kaggle.com/code/ngobuiducanh/team3-safe-pid-water-20261126?scriptVersionId=374275778)

## Ngày 30/11/2026 — Ghi nhận Base chung để phát triển

Cập nhật quyết định nhóm dùng `pid_water` làm Base chung, lập hồ sơ nguồn và đối chiếu code với bản official, bản B đã benchmark và Safe V2 trên Kaggle.

VERIFIED: Hai file điều khiển PID hiện tại có cùng nội dung với các phiên bản tham chiếu sau khi chuẩn hóa ký tự xuống dòng. Đã kiểm tra lại phép tính loss của năm kịch bản DEV-SMALL trong kết quả B, loss trung bình `pid_water` là 0,08769696. Safe V2 của nhóm có Public Score 0,07414.

Nhóm có một bộ điều khiển chung để đo tác động của từng module. Điểm DEV-SMALL và Public Score được ghi theo từng tập đánh giá. Bản tổng hợp của B cung cấp mốc đối chiếu, receipt gốc và snapshot cấu hình từng lượt vẫn cần B bàn giao để kiểm tra sâu hơn.

Quyết định: Định danh code nền đang dùng tại `e5363a0` trong `configs/base_lock.yaml`, giữ nguyên các mã phiên bản lịch sử trong bằng chứng. Dùng Base này để dựng phần ghép module và khảo sát năm nhóm actuator của C. Việc giữ hay bỏ thuật toán cải tiến sẽ dựa trên thử nghiệm theo cặp đủ 8.640 bước trên DEV-SMALL.

## Ngày 30/11/2026 — Xây dựng nền ghép module điều khiển

Viết kiểm thử trước rồi xây dựng Composer để ghép Base và các module theo thứ tự A → C → B. Bổ sung Validator kiểm tra định dạng action, giới hạn giá trị và quyền điều khiển của từng thành viên.

A điều khiển van từng phòng, C điều chỉnh các mức đặt của thiết bị trung tâm và B điều khiển bật/tắt. Mỗi module nhận dữ liệu chỉ đọc rồi trả về action mới. Cách này giúp phát hiện việc sửa nhầm lệnh và giữ được đầu ra của Base khi tắt các cải tiến.

VERIFIED: 42 test mới đạt, bao gồm đủ tám tổ hợp bật/tắt module, kiểm tra sai quyền ghi, dữ liệu đầu vào bị sửa và reset trạng thái. Bộ test đã chạy lại đạt 240 test và 34 subtest, có 14 cảnh báo từ dependency. Test Git staging vẫn do thành viên C tự thực hiện theo quy trình đã thống nhất.

VERIFIED: Chạy Composer trên simulator thực với cả ba module tắt, đủ 288 bước của `building_train_1/fairbanks_1`. Các lệnh đầu ra khớp từng byte với `pid_water` và việc reset tái tạo đúng trạng thái ban đầu của bộ điều khiển. Lượt này dùng để kiểm tra ghép nối và tính nhất quán của action.

Nền ghép đã kiểm tra được thứ tự gọi module và phạm vi thay đổi action. Với áp suất, cần xác minh từng actuator trước khi cấp quyền ghi vì metadata còn gom cả field chưa nhận diện vào cùng một danh sách. Test tình huống B bật máy xác nhận các mức đặt continuous của C được giữ nguyên.

Quyết định: Dùng foundation này để tiếp nhận module theo cùng interface. Tiếp theo hoàn thiện C04 để có bảng actuator của C, phối hợp A bổ sung interface/reset và cùng B chốt mức đặt khi khởi động máy trước khi đo tổ hợp thuật toán thật.


## Ngày 01/12/2026 — Kiểm tra và củng cố nền tích hợp

Bổ sung các tình huống kiểm thử rồi hoàn thiện Composer và Validator. Tập trung vào metadata thiếu hoặc sai, module sửa nhầm lệnh, các mảng dùng chung bộ nhớ và trạng thái bộ điều khiển khi bắt đầu episode mới. Giữ nguyên PID-water làm Base, chưa thêm thuật toán tối ưu thiết bị trung tâm.

Hai biến có thể cùng tham chiếu một vùng nhớ: sửa action ở module sau có thể làm thay đổi dữ liệu của module trước. Vì vậy, mỗi module nhận bản sao chỉ đọc và phải trả về các mảng mới. PID còn lưu sai lệch tích lũy qua các bước; nếu tạo lại PID mỗi bước hoặc quên reset giữa các episode thì phép so sánh với Base sẽ sai. Composer gọi Base đúng một lần mỗi bước và tạo lại trạng thái khi reset. Ngữ cảnh truyền cho module do Composer tạo từ feature flags, không lấy thêm dữ liệu tùy ý từ bên ngoài.

VERIFIED: 81 test foundation đạt. Bộ regression đã chạy đạt 279 test và 34 subtest, có 14 cảnh báo từ thư viện; pytest ghi nhận 91,60 giây, thời gian wall của tiến trình là 93,294 giây. Test có thao tác Git trong repo tạm tiếp tục dành cho thành viên C tự thực hiện, chưa chạy lại trong lượt này. Các thời gian trên đo tiến trình kiểm thử.

VERIFIED: So sánh hai instance PID-water độc lập: một instance chạy trực tiếp, một instance nằm trong Composer với A/B/C tắt. Mỗi trường hợp dùng hai episode, mỗi episode 32 observation tổng hợp liên tiếp; kiểm tra tòa nhà giả lập có 1 AHU/1 zone và 2 AHU/3 zone, cả thứ tự mapping ban đầu và xáo trộn. Action khớp từng byte ở mọi bước. Thử nghiệm này kiểm tra cách giữ và reset trạng thái, chưa đánh giá hiệu quả điều khiển trong simulator.

Nền ghép đã phát hiện được các lỗi quan trọng về định dạng, quyền ghi và dữ liệu dùng chung. Kết quả hiện tại hỗ trợ việc tiếp nhận module theo cùng quy ước. Smoke simulator 288 bước ngày 30/11 thuộc bản code trước; chưa chạy lại smoke hoặc đánh giá đủ 8.640 bước với code ngày 01/12, nên chưa có kết luận cải thiện điểm.

Quyết định: Giữ thứ tự Base → A → C → B. Trình phần nền tích hợp để review trước khi chuyển sang Plant Audit/C05. A cần bàn giao module có copy action, reset và khai báo quyền ghi; B cần review cách đăng ký policy ghép trong runner; A/B/C cần thống nhất mức đặt khi bật máy. Chưa sửa thuật toán A/B, chưa sửa runner dùng chung và chưa cấp quyền áp suất khi chưa có mapping được đối chiếu.

Composer/Validator và bộ kiểm thử là phần tích hợp của thành viên C. PID-water được kế thừa từ starter kit theo Apache-2.0. Hash nguồn và log chi tiết được lưu riêng trong bộ bằng chứng local.

## Ngày 01/12/2026 — C04: khảo sát thiết bị trung tâm và lựa chọn hướng nghiên cứu

Đối chiếu năm nhóm lệnh của C với metadata, phép chuẩn hóa và công thức thiết bị trong source. Phân tích kết quả Base hiện có, các tương tác giữa gió–nước–van phòng và bàn giao khi B bật/tắt. Đọc source tại `101033c`, giữ nguyên PID-water và code của các thành viên.

Lệnh điều khiển là mức đặt mong muốn, khác phản ứng vật lý thực. AHU chỉ làm lạnh khí hỗn hợp, còn VAV reheat cấp nhiệt từ nước. Tăng nhiệt độ gió đặt không làm khí nóng hơn khi khí hỗn hợp vốn lạnh hơn mức đặt. Áp suất tăng lưu lượng nhưng tốn điện; sau khi chạm giới hạn lưu lượng hoặc nhiệt coil, tăng tiếp có thể không tăng nhiệt hữu ích. Nước có quán tính nên nhiệt độ sensor không thay ngay theo setpoint. Các đơn vị áp gió Pa và áp nước bar phải được phân biệt.

VERIFIED FROM SOURCE: Đối chiếu đủ 30 config train công khai cho năm nhóm actuator; xác minh mapping áp suất theo tên field của các layout hiện có, không đưa slot cố định vào controller. Phát hiện metadata còn gom field chưa nhận diện vào pressure_indices và chưa có đầy đủ ordered action-name binding cho unseen. Base mặc định điều khiển AHU theo nhiệt độ trung bình và band lịch; các tùy chọn worst-zone/sensor-band không tự bật. Cơ chế economizer và water reset đã tồn tại, nên cải tiến C phải có đóng góp được đo riêng.

VERIFIED FROM EXPERIMENT, dữ liệu lịch sử: Tính lại đủ 15 kết quả DEV-SMALL; mean Base là 0,08769696. Comfort/Energy Cost/Carbon đóng góp tương ứng 45,33%/23,75%/30,92%. Riêng Fairbanks, loss là 0,30178389 và Energy+Carbon chiếm 69,05%. Kiểm tra ba CSV Fairbanks đủ 8.640 dòng mỗi file, finite và đồng bộ thời gian; tổng reward khớp summary. Đây là kiểm lại dữ liệu chạy cũ, không phải kết quả simulator mới.

UNKNOWN: Bản A giảm loss Fairbanks chủ yếu ở Energy+Carbon, còn Comfort giảm rất ít. Denver/Phoenix cho thấy tiết kiệm năng lượng có thể không bù được comfort xấu hơn. Chưa có pressure/water/valve trace và receipt đầy đủ để kết luận thiếu nhiệt, thiếu lưu lượng hay thiết bị nào gây phần lớn chi phí. Mức tiêu hao khi không có người chưa được coi toàn bộ là lãng phí vì còn nhiệt tích trữ và nhu cầu khởi động. Không tối ưu riêng Fairbanks hoặc so candidate mới với shipped reference khác phiên bản mô phỏng.

HYPOTHESIS: Ưu tiên nghiên cứu H1 điều chỉnh áp suất AHU theo nhu cầu/giới hạn flow; H2 phối hợp nhiệt độ gió–gió hồi; H3 reset áp suất nước và giữ nhiệt độ nước Base để tách tác động. Điểm heuristic lần lượt 3,80/3,60/3,25 trên thang 5 theo trọng số đã thống nhất; chưa phải dự báo hoặc kết quả giảm loss. H1 chỉ sửa áp suất, không bật được AHU khi Base tắt; vấn đề đó cần scheduling B và phối hợp cả nhóm. Mỗi hướng có cơ chế, features hợp lệ, tham số, rủi ro, điều kiện bác bỏ và paired comparison đủ năm scenario × 8.640 bước mỗi phía trong tài liệu C04.

Quyết định: Bàn giao C04 để review và cùng chọn một hướng C05. Trước khi bật thuật toán áp suất cần mapping và startup contract B–C: C chạy trước B nên không được coi discrete của Base là quyết định bật cuối cùng. B cần bàn giao receipts/trace và review đăng ký runner; A bàn giao module đúng interface. Smoke 288 bước trên Composer hiện tại đã được đề xuất riêng để kiểm tra compatibility, chưa chạy và không dùng đánh giá chất lượng điều khiển. Chưa sửa thuật toán, mở rộng Composer, fit model, chạy simulator hoặc thực hiện thao tác ghi Git hoặc Kaggle trong C04.

Chi tiết công thức, bảng kết quả và file/function cần đọc nằm trong [C04 Plant Audit](C04_PLANT_AUDIT.md). Các phép tính và hash kiểm chứng được lưu trong hồ sơ thực nghiệm local.

Hai câu hỏi tự kiểm tra:

1. Vì sao tăng SAT từ 295 K lên 305 K có thể không làm khí cấp nóng hơn khi AHU đang chạy?
2. Nếu hạ áp giúp điện quạt giảm, tại sao vẫn có thể khiến official loss tăng và cần chạy đủ 8.640 bước trên cả năm scenario?

## Ngày 02/12/2026 — C05: hiện thực H1b điều chỉnh áp suất AHU

Sau khi review C04 và thiết kế, lựa chọn H1b làm giả thuyết MVP để thực nghiệm. Viết Module C1 trong `team/policy/module_c.py` và kiểm thử trước khi hoàn thiện từng phần. Chỉ điều chỉnh áp suất gió AHU, giữ nguyên Base PID-water và code A/B/Composer/Validator/runner.

H1b điều chỉnh áp suất quanh mức Base, với độ lệch được giới hạn. TRIM giảm áp khi nhu cầu thấp. RESPOND tăng phần hiệu chỉnh khi có nhu cầu làm mát và bằng chứng khí cấp có tác dụng. RECOVER đưa phần hiệu chỉnh về Base khi thiếu nhiệt hoặc chưa rõ khả năng làm mát; HOLD giữ độ lệch cũ. Damper mở cao chưa đủ để quyết định tăng áp. Controller không tăng vượt Base để xử lý thiếu nhiệt. Bốn tham số khởi tạo là e_on = 0,25 K, gamma = 0,025, rho = 0,15, M = 3; chưa tuning.

Cần tách ba đại lượng: phần hiệu chỉnh, áp suất yêu cầu và phản ứng vật lý thực. Dwell đếm điều kiện liên tiếp; interval xác định thời điểm cập nhật. Hai bộ đếm cùng dùng M = 3 nhưng hoạt động riêng. Khi chạm giới hạn, trạng thái bám theo phần hiệu chỉnh đã phát dưới dạng float32 để tránh tích lũy quá mức. Thiếu dữ liệu hoặc mapping thì trả ngay action upstream, kể cả khi vượt giới hạn tốc độ thông thường. Ở chế độ HOLD, độ lệch cũ vẫn được cộng vào mức Base mới.

VERIFIED FROM EXPERIMENT, dữ liệu tổng hợp: 45 test C1 đạt; nhóm targeted gồm 126 test đạt trong 0,40 s. Regression đạt 324 test và34 subtest, có 14 cảnh báo thư viện; pytest 84,33 s, wall tiến trình85,375 s, exit 0. Test Git staging vẫn do thành viên C tự chạy. Đã kiểm tra reset, kích thước tòa nhà và mapping khác nhau, quyền ghi action, bản sao dữ liệu và all-flags-off parity qua các test Composer hiện có. Khi B tắt, module hoạt động; khi B bật nhưng chưa thống nhất handoff, module giữ nguyên action.

Bốn zone hơi nóng hơn band, reheat 0 và máy đã ON ổn định. Sau3 quan sát cùng điều kiện, với Base400 Pa, pressure span 2000 Pa và correction ban đầu0, một nấc TRIM giảm 50 Pa. Requested pressure xấp xỉ350 Pa, normalized action xấp xỉ−0,65. Ví dụ được tính lại bằng class thật trên dữ liệu tổng hợp; chưa chạy simulator hoặc chứng minh giảm điện/loss.

Integration test cho thấy metadata chỉ đọc của Composer cần được snapshot đúng trong C1. Review kỹ thuật còn phát hiện normalizer lỗi ở một AHU làm mất cả binding các AHU khác; đã thêm 2 test đỏ rồi sửa fallback theo từng AHU. Diagnostics tách số timestep và AHU-step để tránh báo sai activation. Review patch không còn finding cần sửa; việc chấp thuận tích hợp vẫn do người phụ trách quyết định.

UNKNOWN: Resolver đối chiếu named action records, không hard-code index train và không cấp quyền HWS/unknown. Test kiểm thêm dictionary runtime lịch sử hai building. Tuy nhiên, đây là cách dùng chỉ dành cho local; chưa có binding an toàn được chứng minh cho Kaggle unseen. Nếu không có records hợp lệ, C1 giữ action Base, không được dùng score bằng Base làm chứng cứ H1 hoạt động. Runner registry/config provenance và startup khi B bật còn cần B review; C1 hiện no-op nếu B enabled chưa handoff.

Quyết định: Bàn giao implementation/diff và phần giải thích để review. Chưa chạy smoke/full DEV-SMALL, chưa có kết luận H1b cải thiện official loss hoặc tốt hơn H1a, chưa C06/tuning/holdout hoặc thao tác ghi Git hoặc Kaggle. Đề xuất smoke 288 bước cho compatibility/activation trong scope local-only nếu được duyệt, sau đó mới xin chạy paired E00/E01 đủ 5 scenario×8640 mỗi phía cùng source và config.

[Tài liệu đọc hiểu C05 và ngân sách thực nghiệm đề xuất](C05_H1B_IMPLEMENTATION.md) chỉ rõ function, state, diagnostics và những gì chưa chứng minh. Lượt này chưa đo riêng thời gian CPU.

Hai câu hỏi tự kiểm tra:

1. Nếu Base tăng 400→450 Pa và C đang HOLD correction−50 Pa, C phải phát bao nhiêu Pa? Vì sao trả lại450 Pa sẽ sai logic HOLD?
2. Nếu binding_scopeUNVERIFIED và modified_timesteps0, score bằng Base có chứng minh H1 hiệu quả không? Trước simulation cần chốt điều gì?

## Ngày 02/12/2026 — Deadline Mode: kiểm tra đường nộp và khóa phạm vi

Ưu tiên hai candidate mới, kiểm tra khả năng triển khai trước khi dùng ngân sách simulator. Đối chiếu thêm metadata builder và serializer từ Data Kaggle; evaluate tải về khớp byte local. Relay mã hóa dictionary bằng protobuf map nên không dùng thứ tự tên normalizer để cấp quyền pressure.

Kiểm tra tổng hợp bằng metadata helper thật tìm được hai layout có binding pressure khác nhau nhưng role/normalizer metadata giống nhau; protobuf Struct cho thấy thứ tự key bị đổi. Đây là bằng chứng hạn chế schema, chưa phải actual relay hoặc simulation. C1 vẫn local-only/fail-closed; chưa có candidate C1 đủ điều kiện nộp.

Builder notebook không còn ghi cứng ngày 26/11, commit A cũ hoặc trạng thái G1 suy đoán. Bảy kiểm thử đóng gói đạt; đối chiếu trước/sau cho thấy toàn bộ cell mã và metadata notebook giữ nguyên. Không sửa thuật toán A/B/C/Base hoặc shared runner trong milestone này.

Không chạy benchmark C1 no-op. Đã đọc A `67e550c`, phát hiện thay đổi đón đầu chỉ nâng ngưỡng sưởi và xử lý AHU OFF; đề xuất làm dự phòng nhưng chờ xác nhận nhóm và ngân sách. UI Kaggle có checkpoint A Stage1 e2c9ae5 V2 Succeeded/0.04832; không gán kết quả đó cho bản A mới. Không simulator mới hoặc thao tác ghi Git hoặc Kaggle.

Chốt bản fallback được nhóm duyệt và ngân sách smoke/full, kiểm chứng rồi mới đóng gói candidate. [Debt Register](DEBT_REGISTER.md) lưu phần cần học/review và các kiểm chứng còn thiếu; không tự mở rộng refactor trong sprint.

## Ngày 02/12/2026 — Candidate A67: tích hợp và kiểm tra trước full benchmark

Sau khi C1 bị chặn ở inference binding, chuyển sang A revision `67e550c46e9208883f4d2ccb65b4d8cfda134b0e` theo quyết định của nhóm; thành viên C xác nhận A cho phép sử dụng đúng revision. Chép nguyên hai file policy, kiểm git-blob hash và giữ bản trước khi chép; không merge hoặc tự sửa thuật toán A. C1 đóng băng, không nghiên cứu mapping/Composer thêm trong sprint.

Đã tải notebook checkpoint A đã Succeeded/0.04832, Version 2 ID 374336850; hai class A bên trong khớp AST với e2c9ae5. Bản A67 thay đổi trực tiếp xử lý AHU OFF và preconditioning chỉ nâng ngưỡng sưởi. Ví dụ tổng hợp 297,5 K trước giờ làm: damper cũ−0,475, bản mới−1,0. Đây là khác biệt numerical, chưa phải gain simulator.

88 kiểm thử trọng tâm đạt. Replay tổng hợp192 bước xác nhận code nhúng khớp source, tắt A thì khớp Base, không sửa đầu vào và chỉ thay van phòng. Smoke A288 bước mất 30,559 s; Base288 bước mất 21,422 s; cả hai đều đạt. Tại thời điểm này, full paired trên năm DEV-SMALL đang chạy: mỗi policy8640 bước, một worker, timeout1800s/job, tối đa10 full jobs và hard budget4 giờ. Base lịch sử không được tái sử dụng vì thiếu receipt gốc đủ để kiểm tra nguồn. Cấu hình, hash mã nguồn, notebook và receipt được lưu local; chưa có score Kaggle mới.

Đóng góp của C ở milestone này là kiểm chứng source, tích hợp, thiết kế/chạy đối chứng và đóng gói. Không nhận thuật toán A hoặc kết quả policy chung là thuật toán mới do C tự phát triển.

## Ngày 02/12/2026 — Hoàn tất đối chứng và bàn giao candidate A67

Mục đích và phương pháp: Kiểm chứng bản A được nhóm cho phép dùng trước khi nộp; giữ nguyên source A67 và Base official, A bật/B-C tắt. Chạy lại paired Base/A trên đúng năm DEV-SMALL, đủ 8640 bước mỗi bên, một worker; không tái dùng receipt lịch sử thiếu provenance. Đối chiếu hash mã nguồn, cấu hình và dữ liệu đầu vào, môi trường, timestamp và occupancy giống nhau theo cặp; kiểm phần thưởng và nhiệt độ hữu hạn, số bước đủ, loss dựng lại từ các thành phần khớp.

| Scenario | Base loss | A67 loss |
|---|---:|---:|
| fairbanks_1 | 0.301784 | 0.097649 |
| denver_8 | 0.041308 | 0.040415 |
| phoenix_8 | 0.030241 | 0.029523 |
| atlanta_6 | 0.030351 | 0.026088 |
| singapore_6 | 0.034801 | 0.028828 |
| **Trung bình** | **0.087697** | **0.044500** |

VERIFIED FROM EXPERIMENT: official loss trung bình local giảm 49.26%; cả 5 scenario đều giảm tổng loss. Contribution trung bình của Comfort/Energy/Carbon giảm 28.82%/63.62%/68.18%. Các contribution đã chuẩn hóa và nhân trọng số, không mang đơn vị USD hay kgCO2. Riêng Denver, Comfort tăng 5.36% dù tổng loss giảm 2.16%. Batch gồm 2 smoke+10 full mất 3397.87 s (~56.63 phút), không có lỗi hoặc timeout. Thời gian CPU được ghi trong biên nhận gốc.

Quyết định: Bàn giao A67-MVP-20261202 để thành viên C tự Save Version/Submit. Notebook self-contained, CPU/Internet OFF; source/config/flags, original-embedded hashes, LICENSE/NOTICE, benchmark receipts và rollback Safe V2 đã được đóng gói. Notebook SHA256: `41736eba77cec829d9b3d5ac163ef8588f636e5f286c45e07135e1972200b9f8`. Chưa có điểm Kaggle mới hoặc kết luận private generalization;0.04832 thuộc checkpoint cũ V2. C1 vẫn đóng băng và chưa chạy simulator.

HYPOTHESIS tại thời điểm bàn giao A67: giảm cường độ sưởi có thể hạn chế dao động nhiệt. Trajectory Atlanta có bước nhảy cảm biến 12.93 K; nghiên cứu cũ của A từng thử bỏ nấc tăng gió sưởi và giảm độ nhạy reheat. Cấu hình đề xuất là A67-SoftHeat, giữ source và đổi max_heating_damper = 0.35→0, zone_reheat_full_k = 1→2. Khi đề xuất, phương án chưa triển khai, còn cần A đồng ý và thành viên C duyệt 5 full jobs bổ sung; đối chứng dùng A67/Base vừa khóa. Kết quả460 bước lịch sử chỉ gợi ý hướng thử, chưa chứng minh cải thiện.

Kết quả thuật toán A67 thuộc policy của nhóm: A sở hữu điều khiển van phòng, official authors sở hữu Base; C đóng góp kiểm chứng, tích hợp, phân tích loss và thực nghiệm và đóng gói. Các phần cần học/review và kiểm chứng còn thiếu được giữ trong Debt Register để phục hồi sau sprint.

## Ngày 02/12/2026 — Hoàn thiện trình bày notebook nộp bài

Rút phần Markdown của notebook từ 6 cell xuống 2 cell, bỏ các ghi chú nội bộ lặp lại về G1/trạng thái/hash khỏi phần hiển thị và giữ nguồn, giấy phép, ghi công. Sửa template builder để các lần xuất sau dùng cùng cách trình bày ngắn. Giữ tên file thành viên C đã chọn: `team3-mvp-20261202.ipynb`.

Đối chiếu xác nhận 7 code cells và toàn bộ metadata/config của notebook giữ nguyên; code nguồn trong bản xuất Safe và A trước/sau thay đổi builder cũng giống nhau.7 kiểm thử đóng gói đạt; không chạy lại simulator vì controller không đổi. Notebook SHA256 mới do thay Markdown: `0aeeceae16afd5805b53a32f0edbbd18bcba2df42bc482c31aa9f77363ca123c`. Manifest/checksum/gói hồ sơ đã đồng bộ, bản trước khi sửa được giữ riêng. Đây vẫn là Candidate 1 A67, không phải thuật toán hoặc candidate thứ hai.

## Ngày 02/12/2026 — Submission 1 đã gửi, đang chờ chấm

Theo thông tin thành viên C cung cấp, notebook **Team3 MVP 20261202**, Version **#3**, có notebook status **Successful** và competition submission status **Scoring**. Version **#2 Cancelled**. SHA256 artifact được thành viên C xác nhận và đã đối chiếu local: `0aeeceae16afd5805b53a32f0edbbd18bcba2df42bc482c31aa9f77363ca123c`.

Đây là receipt **USER_REPORTED**; chưa có Public Score, chưa ghi nhận competition chấm thành công. Hồ sơ chưa có URL/scriptVersionId/submissionId nên các trường này còn UNKNOWN. Thành viên C tự upload, Save Version và Submit. Member A đã được thành viên C xác nhận cho phép cấu hình SoftHeat trên source 67e550c, chỉ max_heating_damper = 0.35→0 và zone_reheat_full_k = 1→2. Tiếp tục smoke+5 full jobs theo ngân sách đã duyệt, tái sử dụng paired references hiện có.

## Ngày 02/12/2026 — Candidate 2: đối chứng SoftHeat và quyết định nghiên cứu

Công việc và mục đích: Kiểm chứng một cấu hình giảm cường độ sưởi do A cho phép, trên cùng source `67e550c46e9208883f4d2ccb65b4d8cfda134b0e`. Chỉ đổi `max_heating_damper: 0.35→0.0` và `zone_reheat_full_k: 1.0→2.0`; A bật, B/C tắt. Không sửa logic A/Base/Composer hoặc tiếp tục C1.

VERIFIED FROM EXPERIMENT: chạy smoke 288 bước để kiểm tra tương thích, sau đó chạy đủ năm DEV-SMALL, mỗi scenario 8640 bước. Tái sử dụng đối chứng Base/MVP đã khóa sau khi kiểm lại source/config/input, môi trường, trọng số reward, timestamp/occupancy và tổng từng thành phần từ CSV. Loss được tính lại bằng bộ chấm chính thức. Evaluator chạy chính TransferPolicy nhúng trong notebook có hash đã khóa.

| Scenario | Locked Base | A67-MVP | A67-SoftHeat |
|---|---:|---:|---:|
| fairbanks_1 | 0.301784 | 0.097649 | 0.145716 |
| denver_8 | 0.041308 | 0.040415 | 0.043199 |
| phoenix_8 | 0.030241 | 0.029523 | 0.029704 |
| atlanta_6 | 0.030351 | 0.026088 | 0.020415 |
| singapore_6 | 0.034801 | 0.028828 | 0.025589 |
| **Mean** | **0.087697** | **0.044500** | **0.052924** |

Mean contribution Comfort/Energy Cost/Carbon, đã chuẩn hóa và nhân trọng số: Base: 0.039754/0.020824/0.027119; MVP: 0.028296/0.007576/0.008628; SoftHeat: 0.037639/0.007392/0.007893.

SoftHeat có loss trung bình tăng +18.93% so MVP, với 3/5 scenario kém hơn. MVP vẫn là ứng viên ưu tiên. Thành viên C chọn tự nộp SoftHeat để nghiên cứu dù kết quả trung bình xấu hơn; chưa chọn Final và chưa ghi nhận SoftHeat là cải tiến.

Tăng mẫu số reheat từ 1 K lên 2 K làm giảm lệnh sưởi ở cùng effort. Đặt cap damper bằng 0 bỏ phần mở thêm gió khi sưởi; lưu lượng thực tế vẫn có thể lớn hơn 0. HYPOTHESIS là giảm cường độ sưởi đã làm Comfort xấu đi, nhưng hai tham số được đổi cùng lúc nên chưa xác định tác động riêng. Heating shortfall thực tế còn UNKNOWN vì thiếu heating-band/reheat-valve trajectory. Không tuning tiếp và không dùng smoke score để chọn thuật toán.

Bàn giao: 90 kiểm thử trọng tâm đạt; synthetic replay 192 bước,96 bước khác MVP; smoke và5 full đạt. SoftHeat batch 1840.981 s; tổng active batch 5238.851 s (gồm batch Base/A67 trước, loại thời gian chờ thành viên C), dưới 4 giờ và kết thúc trong ngày 02/12 theo giờ Việt Nam. Notebook `team3-softheat-20261202.ipynb`, SHA256 `992767c0305cb9914914e52b0b58d82d5342d12714a16af7e54fd08890ddec82`; config/manifest/receipts/source references/license và snapshot giữ local. Full gateway SoftHeat và submission2 chưa chạy. Submission 1: thành viên C báo Version 3 Successful/competition Scoring; chưa Public Score, Version 2 Cancelled. Thành viên C phụ trách các thao tác Git và nộp Kaggle.

Đóng góp: A sở hữu thuật toán zone và xác nhận cấu hình; official authors sở hữu PID-water; C tích hợp, kiểm chứng, phân tích kết quả và đóng gói. Các khoản cần học/review và kiểm chứng còn thiếu lưu trong Debt Register; không nhận kết quả chung là thuật toán riêng của C.


## Ngày 07/12/2026 — C07 instrumentation và các short screens HeatTrim

Đã hoàn thành observer/trace tại driver và kiểm thử focused. Replay tổng hợp kiểm action/state parity, số lần gọi ML, reset, branch switch và failure receipt. Bounds lấy từ Box.low/high. Package continuous bổ sung fallback về grid/idle incumbent khi solver lỗi, đồng thời để interruption và timeout truyền ra.

Các lượt dưới đây đều reset mới, warmup 0, mỗi cửa sổ 288 bước, một worker/thread. C07 diagnostic ban đầu thuộc HeatTrim local V1. Các đối chứng grid, weighting và continuous dùng riêng Water Reset V2 script 378972220, notebook SHA256 ebf28ea958339be8d19932d07e35760a7e52fb94b048c8664ffd714dddad475e. Public 0.02403 là REPORTED từ Leader kiểm Kaggle. Source và số học local được đối chiếu trực tiếp.

| Vòng | Fairbanks loss hoặc delta so V2 | Phoenix delta | Tổng wall |
| --- | ---: | ---: | ---: |
| C07 diagnostic V1 | 0.068194629 | Loss 0.005948938 | 52.45 s |
| Grid thêm 300/600 Pa | -0.089656% | 0% | 99.29 s |
| Uniform weighting | +0.104527% | 0% | 139.06 s cho baseline/U/P |
| Room persistence bounded | +0.058981% | 0% | Cùng batch U/P |
| Continuous pressure | -0.001969% | 0% | 113.80 s |

P giảm comfort contribution 0.2602% nhưng tăng cost 0.3076% và carbon 0.0716% ở Fairbanks. Continuous giảm cost 0.4137%, tăng comfort contribution 0.2859% và carbon 0.0608%. Các contribution đã chuẩn hóa và nhân trọng số. Các kết quả thể hiện tradeoff trên hai cửa sổ đã dùng để nghiên cứu. C1 vẫn frozen, full validation và holdout chưa chạy trong các vòng này.

SCREEN_REJECT theo ngưỡng giảm loss 2% được giữ nguyên trong receipts lịch sử. Sau các lượt này, người dùng bỏ 2% làm gate cứng. Quyết định hiện tại là chưa ưu tiên promote từ các short screens, giữ evidence để phân tích tiếp. Policy fallback là 0 trong các lượt đã ghi. Số solver failure của continuous là UNKNOWN do package freeze chưa có counter riêng.

Evidence nhỏ có thể chia sẻ nằm tại [c07_evidence/summary.json](c07_evidence/summary.json). Package, raw trace, metadata, log và receipts đầy đủ được lưu trong archive local ignored theo experiment ID, kèm SHA256 và bản sao chỉ đọc. Các thao tác Git và Kaggle thuộc thành viên C. Việc ghi checkpoint này giữ nguyên Git index.

Nghiên cứu B đã có lower_energy_penalty/combined trong team_tools/pilot_hvac_cold_sweep.py, dùng ReadbackDispatchPolicy với water_price 0.025, fan_price 0.12 và các cấu hình horizon riêng. Ablation tiếp theo của C sẽ tách heating penalty ở nhánh extreme trên exact Water Reset V2. Kết quả sweep cũ giữ phạm vi lịch sử.

Scalar reward và các normalized components lưu bằng protobuf float. Summary giữ nguyên số gốc và ghi residual tái dựng contribution, kiểm trong tolerance 1e-9.

Nguồn phương pháp được chuyển từ audit tài liệu HVAC ngày 07/12. G36 field study hỗ trợ khảo sát demand-based reset. Economic MPC field demonstration hỗ trợ xem xét joint plant objective. Kết quả tiết kiệm của các nguồn là REPORTED từ audit nguồn, có khác biệt về khí hậu, thiết bị và cách đo. Chưa suy ra gain cho competition. [G36 field study](https://eta-publications.lbl.gov/sites/default/files/2026-08/3_0959_1434_000727_deshpande_final.pdf) · [Zanetti et al., Energy and Buildings 2025](https://doi.org/10.1016/j.enbuild.2025.116097) · [LBNL SupplyFan implementation](https://simulationresearch.lbl.gov/modelica/releases/latest/help/Buildings_Controls_OBC_ASHRAE_G36_AHUs_MultiZone_VAV_SetPoints.html#Buildings.Controls.OBC.ASHRAE.G36.AHUs.MultiZone.VAV.SetPoints.SupplyFan) · [LBNL terminal requests](https://simulationresearch.lbl.gov/modelica/releases/latest/help/Buildings_Controls_OBC_ASHRAE_G36_TerminalUnits_Reheat_Subsequences.html#Buildings.Controls.OBC.ASHRAE.G36.TerminalUnits.Reheat.Subsequences.SystemRequests)

Đóng góp được giữ đúng nguồn. PID-water, simulator và scorer kế thừa official starter kit Apache-2.0. Policy HeatTrim/Water Reset V2 thuộc nguồn nhóm. C phê duyệt và sở hữu quá trình tích hợp, kiểm chứng, lưu evidence. AI hỗ trợ instrumentation, package thí nghiệm, tests, phân tích số học và checkpoint. Các package thử nghiệm độc lập giữ source ML/update/prior/reset theo baseline đã ghim.


## Ngày 07/12/2026 — C07: độ nhạy heating penalty trên Water Reset V2

Thử nghiệm exploratory-only `sb-heat-penalty-screen-20261207-r1` dùng exact V2 script 378972220, giữ notebook và 14 baseline payload đã ghim ở mục trước. Candidate chỉ đổi `hvac_thermal_dispatch.plan_air_handler`; 13 payload khác, ML/update/prior/reset, demand, trim, horizon, water reset, normal planner và lưới 25 cặp giữ nguyên. Nghiên cứu B đã thử energy penalty trên path khác; đây là ablation tách heating penalty tại nhánh extreme của V2.

Objective: `error_kW + .12*(fan_kW + cooling_kW) + lambda_heat*sum(estimated_coil_lift_kW)`, với lambda `.06/.12/.24`. Mặc định `.12` giữ nguyên thứ tự phép toán cũ để bảo toàn parity. Idle comparator không đổi; `estimated_plant_kw` vẫn là tổng ước lượng fan/cooling/heating. Heating lift là dự đoán của planner, không phải gas consumption hay cost/carbon đo chính xác.

Reviewer PASS bản freeze trước simulator. 15 focused tests trước bản sửa driver đạt trong 24.84 s: default action/state parity và số lời gọi ML trên chuỗi tổng hợp qua reset/mode switch. Sau sửa driver-only, 10 tests chọn lọc đạt trong 2.08 s; Reviewer chạy độc lập 10 tests đạt trong 3.93 s, tái hiện lỗi cũ bằng bỏ handler trong bộ nhớ. Không cộng hai lần chạy thành số tests độc lập. Lỗi tổng hợp NaN/Inf có failure receipt và truyền tiếp exception; interruption/timeout không bị nuốt.

Chạy 6 jobs tuần tự, fresh process, reset tại thời điểm chọn, warmup 0, mỗi job 288 bước, một worker/thread. Fairbanks bắt đầu 2023-01-11 17:00; Phoenix bắt đầu 2023-11-20 05:00. Tổng batch 153.6714 s trong shared deadline 600 s. Tất cả SUCCEEDED; technical VALID. Đã đối chiếu config/input/source pins, timestamps/occupancy và phép cộng CSV; residual contribution nằm trong 1e-9.

| Lambda | Fairbanks loss | Delta loss | Delta comfort | Delta cost | Delta carbon | Phoenix loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| .12 baseline | 0.068194629 | 0% | 0% | 0% | 0% | 0.005943986 |
| .06 low | 0.068656763 | +0.677670% | +0.056801% | +1.041477% | +0.749722% | 0.005943986 |
| .24 high | 0.068000483 | -0.284693% | +3.836296% | -1.699838% | -1.158715% | 0.005943986 |

Các contribution đã chuẩn hóa và nhân trọng số; dấu dương là loss thành phần tăng. Phoenix không thay đổi ở cả hai arms và không đi vào extreme trong cửa sổ này. Low làm tổng loss Fairbanks tăng. High giảm tổng loss Fairbanks nhưng làm comfort xấu đi. Theo tiêu chí đã khai trước, high thuộc diện cân nhắc validation rộng hơn vì không tăng loss ở hai cửa sổ và giảm ít nhất một với tolerance 1e-9. Không áp gate 2%; chưa promote, chưa full validation và không tune thêm lambda sau kết quả.

Source thermal baseline SHA256 `66820e011e07f3c81917742cda5abf358c959e849fb31f728d08277bcecc0c7a`; candidate `8b1dc92ec03cfa570359019976192111310b815374bd9440cedf70d3d68ca7a2`. Manifest SHA256 `2d5d34949bb2743b71f0f2ea230361ceb2f357dc757ce519bd669053797b43f7`. Package checksum SHA256 `46e63c3ec43f4fd45e07fe5336010e13c2bf43c135a6b1a68ccd8f449acd3cf2`. Exact job metrics và receipt hashes bổ sung vào [summary hiện có](c07_evidence/summary.json); giữ nguyên entries và receipts lịch sử. Raw package/results được lưu archive ignored mới, tách archive C07 đã đóng băng.

Đóng góp: policy/ML từ nguồn nhóm và official baseline giữ attribution; C quyết định phạm vi nghiên cứu và ngân sách, AI hỗ trợ triển khai ablation, instrumentation, tests, phân tích và lưu evidence; Reviewer kiểm độc lập. Không Git write, Kaggle hoặc holdout. Dừng sau bàn giao để Leader xem tradeoff và chốt bước tiếp.


## Ngày 07/12/2026 — C07: constrained room allocation trên predictor B

Candidate mới là adaptation ý tưởng constrained allocation của [Chen et al., arXiv:2611.33946v1 §4](https://arxiv.org/html/2611.33946v1), không tái lập implicit model một bước của tác giả. Pure planner xét vertices flow/heating trên old25grid + OFF, ưu tiên L1 predicted comfort violation rồi inherited energy proxy. Giữ nguồn ML/prior/update/reset/clipping B, HeatTrim/regimes/water reset và HWS heuristic. Normal giữ horizon 3/2 và tuning cũ; cold dùng forecast 3 bước và bỏ demand() thuần, không thêm update/remember.

Source harness HEAD `ecc6400b98305ea573ae340552acbc66dd02fe01`; baseline exact V2 script378972220, notebook hash giữ như mục trước. Planner/tests C mới trong repo; wiring thử nghiệm riêng. Manifest SHA256 `13daaf2d5963b5c2faa00fdf078bf3f90b3e5a2be6ebcc9e66ece5b799c5e36e`. Package checksum SHA256 `5ec7c9a56cd643dc9a209fb1fd54055a9beccaac32ecc4cfe6b23697e910ffd4`. 27 tests đạt trong 18,05 s; một timing test được kiểm lại sau khi đổi nơi lưu proof sang thư mục tạm. Reviewer PASS pure solver/wiring trước simulator; diagnostic cũng được review VALID.

Chạy 10 local diagnostic jobs, không phải 10 Kaggle submissions: baseline/candidate × 5 case, reset mới, warmup 0, 288 steps/job, fresh process tuần tự, 1 thread, shared 600 s. Tổng 235,3286 s; tất cả SUCCEEDED, fallback 0; candidate planner được gọi 8.928 lần. Các cặp khớp source/input/config/weather/metadata/timestamp/occupancy; official weighted components khớp CSV.

| Case | Base loss | Candidate loss | Delta loss | Occupied steps/arm |
| --- | ---: | ---: | ---: | ---: |
| fairbanks | 0.068194629 | 0.072654809 | +6.540368% | 133 |
| denver | 0.005391655 | 0.005682519 | +5.394714% | 1 |
| phoenix | 0.005943986 | 0.005777541 | -2.800228% | 156 |
| atlanta | 0.000052940 | 0.000050307 | -4.973077% | 1 |
| singapore | 0.001862250 | 0.002200851 | +18.182347% | 0 |

Fairbanks: comfort contribution +0.290842%, cost +9.029761%, carbon +7.729904%; validated AHU ON 726 → 969, OFF 426 → 183. Heating/fan estimates theo tổng planner-call tăng 7,56%/28,12%. Denver: comfort+16.344713%, cost +5.376495%, carbon +4.116809%; ON 1.585 → 1.738, OFF 1.007 → 854; heating/fan estimates tăng 4,16%/11,81%. Các estimates không phải fuel/fan energy đo được. Phoenix comfort contribution giảm 4,805471% nhưng cost/carbon tăng. Chưa xác định đủ nguyên nhân causal từ trace này.

Không có original-band room sample vượt 5 K; max gap khoảng 4,525 K. Thống kê dùng transition sau bước, không trọng số occupancy và không thay official comfort. Denver/Atlanta chỉ 1 occupied step, Singapore 0; chưa đủ occupied comfort coverage. Forecast candidate thường feasible theo band dự đoán nhưng không đồng nghĩa comfort đo thực đạt. Legacy cold baseline không có projected/gain trong trace, nên so sánh forecast đó unavailable.

Verdict nghiên cứu **IMPROVE** nghĩa là cần phát triển/kiểm chứng tiếp, chưa phải claim cải thiện tổng thể hoặc promote. Không gate 2%, không sửa thuật toán/flags/tham số sau batch, không chạy thêm/full/holdout/Kaggle. [Summary hiện có](c07_evidence/summary.json) thêm đúng 10 jobs cùng raw normalized totals, native USD/kg có sẵn, official components, mode/activation/runtime và hashes. Absolute productivity regret USD unavailable vì CSV không lưu field này; không dựng số. Sửa tên count ngoài band và thêm tổng room-transition samples; raw trace/CSV giữ nguyên. Raw/package/scripts được đóng băng trong archive ignored riêng; lịch sử cũ bảo toàn.

Đóng góp: C duyệt hướng/ngân sách; B sở hữu predictor hiện hữu; official baseline/simulator/scorer giữ attribution. AI hỗ trợ planner C, wiring, tests và phân tích; Reviewer kiểm độc lập. Dừng sau checkpoint để Leader chọn phân tích/validation kế tiếp.
