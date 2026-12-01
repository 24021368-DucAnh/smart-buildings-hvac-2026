# Báo cáo tiến độ cá nhân — Thành viên C

Phần việc của thành viên C là khảo sát và cải tiến điều khiển thiết bị trung tâm HVAC, phối hợp tích hợp các module của nhóm và chuẩn bị bài nộp Kaggle. Báo cáo ghi lại công việc đã thực hiện, kiến thức đã tìm hiểu, kết quả thử nghiệm và quyết định cho bước tiếp theo.

## Nội dung chuyên môn đã tìm hiểu

- **PID và anti-windup** Bộ điều khiển dùng sai lệch nhiệt độ, sai lệch tích lũy và mức thay đổi sai lệch để tính lệnh. Giới hạn phần tích phân giúp hạn chế tích lũy quá mức khi thiết bị đã đạt giới hạn điều khiển.
- **Water reset trong `pid_water`** Nhiệt độ nước nóng được điều chỉnh theo nhu cầu sưởi. Cơ chế này giúp hệ thống điều chỉnh mức cấp nhiệt theo trạng thái các phòng. Khi cải tiến phần C, cần đối chiếu với water reset đã có trong Base để xác định thay đổi thực sự của mình.
- **Luồng điều khiển** Policy đọc cảm biến trong `obs`, dùng metadata để tìm đúng vị trí của từng thiết bị rồi trả về `action`. Các mức đặt liên tục được chuẩn hóa trong `[-1, 1]`, còn lệnh bật/tắt dùng `{0, 1}`. Số thiết bị và vị trí lệnh được đọc theo metadata của từng tòa nhà.
- **Cơ sở dùng `pid_water`** Theo quyết định của nhóm, sử dụng bộ điều khiển chính thức này làm nền phát triển. Mã nguồn sẵn có giúp đọc được cơ chế điều khiển và tái chạy để đối chiếu các thay đổi của phần C. Việc lựa chọn module cải tiến sẽ dựa trên thử nghiệm theo cặp cùng điều kiện.

Nguồn tìm hiểu là `smart_buildings/baselines/pid.py`, `smart_buildings/baselines/pid_plus.py`, `smart_buildings/baselines/transfer_policy.py` và `smart_buildings/evaluate.py` trong repo nhóm.

## Ngày 22/11/2026 — Thiết lập môi trường và chạy thử simulator

- **Công việc đã thực hiện** Chạy `pid_water` trên kịch bản `building_train_1/fairbanks_1` trong 288 bước để kiểm tra chương trình trên máy Mac. Phiên bản mã nguồn dùng cho lượt chạy là `78d8b62`.
- **Kết quả thử nghiệm — VERIFIED** Hoàn thành 288/288 bước trong 27,53 giây. Kịch bản có 4 AHU và 39 zone.
- **Nhận xét** Chương trình khởi tạo và chạy được trên máy cá nhân. Chạy ngắn giúp phát hiện lỗi kết nối giữa policy và simulator; kết quả điều khiển cần được đánh giá bằng các lượt đủ 8.640 bước.
- **Quyết định** Tiếp tục kiểm tra một kịch bản đầy đủ và lưu kết quả để đối chiếu ở những lần thử sau.

## Kết quả chạy đầy đủ đã ghi nhận

Ngày thực hiện lượt chạy chưa được xác định từ hồ sơ hiện có.

- **Công việc đã thực hiện** Chạy `pid_water` đủ 8.640 bước trên `building_train_1/fairbanks_1`, sau đó kiểm tra kết quả và tính loss bằng `score_leaderboard.py`.
- **Kết quả thử nghiệm — VERIFIED** Tổng reward là −2.607,41279; loss của kịch bản là 0,30178.
- **Nhận xét** Đã chạy và chấm được một kịch bản đầy đủ. Hồ sơ lượt này còn thiếu SHA mã nguồn, cần đối chiếu lại trước khi dùng làm mốc so sánh cải tiến.
- **Quyết định** Giữ kết quả làm bằng chứng chạy thử ban đầu. Các kết luận lựa chọn thuật toán sẽ dựa trên các cặp chạy có cùng phiên bản Base, cấu hình và độ dài episode.

Kết quả chi tiết được lưu tại `results/c01_full/building_train_1/fairbanks_1/pid_water/summary.json`.

## Ngày 30/11/2026 — Đồng bộ mã nguồn và kiểm tra nền kỹ thuật

- **Công việc đã thực hiện** Đồng bộ nhánh C với mã nguồn chung của nhóm, kiểm tra môi trường Python và chạy bộ kiểm thử trước khi phát triển thuật toán. Nhánh làm việc là `feature/c-safe-baseline`, cập nhật từ `e2c9ae5` lên `e5363a0`.
- **Vấn đề gặp phải và cách xử lý** Môi trường có Python 3.12.16 trên ARM64 và các dependency tương thích, nhưng còn thiếu công cụ chạy test. Đã cài `pytest 9.1.1` theo `uv.lock` để sử dụng cùng phiên bản kiểm thử của dự án.
- **Kết quả kiểm tra** 198 test và 34 subtest đạt khi chạy tự động trên nhánh C, có 14 cảnh báo từ dependency. Test còn lại về nhận diện thay đổi mã nguồn trong Git được người thực hiện tự chạy và xác nhận đạt. Kiểm tra dependency sau cài đặt tiếp tục đạt.
- **Nhận xét** Mã nguồn và môi trường làm việc đã sẵn sàng cho các bước tiếp theo. Bộ kiểm thử giúp kiểm tra hành vi của các công cụ hiện có trước khi thêm thay đổi của C.
- **Quyết định** Hoàn thành Task 1 về môi trường và khả năng tái chạy. Tiếp theo là đối chiếu hồ sơ Safe trên Kaggle và phối hợp với A/B hoàn thiện Common Base Lock trước khi triển khai thuật toán C.

Các log kiểm thử và thông tin phiên bản được lưu riêng trong bộ bằng chứng local. Kết quả test cuối được ghi nhận theo xác nhận của thành viên C trong phiên làm việc.

## Ngày 30/11/2026 — Xác minh bản Safe trên Kaggle

- **Công việc đã thực hiện** Đối chiếu bài nộp Safe của nhóm với bảng Submissions, mở đúng Version 2 và tải notebook để kiểm tra mã nguồn cùng cấu hình chạy.
- **Kết quả kiểm tra — VERIFIED** Bài nộp `Team3 Safe PID-water 20261126`, Version 2, được gửi ngày 26/11/2026 lúc 13:57:09 giờ Việt Nam, có trạng thái `Succeeded` và Public Score 0,07414. Policy sử dụng `PIDWaterResetPolicy`, chạy CPU và tắt Internet theo metadata của V2. Trang version hiển thị thời gian chạy notebook 12 phút 41 giây.
- **Đối chiếu nguồn** Notebook khai báo nguồn nhóm tại `a6bd1a0`, có Apache-2.0 cùng LICENSE/NOTICE. Đã kiểm tra hash các khối mã PID và so nội dung với source Git, có tính đến khác biệt ký tự xuống dòng Windows/Mac. Đã lưu file V2 tải từ Kaggle và SHA256 để nhận diện đúng bản.
- **Nhận xét** Bản Safe đã được hệ thống Kaggle chấm thành công và có thể dùng làm mốc quay về khi thử các bản cải tiến. Việc giữ đúng version và source giúp đối chiếu kết quả giữa các lần nộp.
- **Quyết định** Giữ Safe V2 làm bản dự phòng, tiếp tục dùng Candidate riêng cho các thử nghiệm được nhóm thống nhất. Hồ sơ C02 còn cần bổ sung Submission ID và thời gian chấm hidden nếu truy xuất được, sau đó trình người phụ trách xác nhận G0. Các thông tin về thời gian chạy notebook được ghi đúng phạm vi đo.

[Safe PID-water V2 đã đối chiếu](https://www.kaggle.com/code/ngobuiducanh/team3-safe-pid-water-20261126?scriptVersionId=374275778)

## Ngày 30/11/2026 — Ghi nhận Base chung để phát triển

- **Công việc đã thực hiện** Cập nhật quyết định nhóm dùng `pid_water` làm Base chung, lập hồ sơ nguồn và đối chiếu code với bản official, bản B đã benchmark và Safe V2 trên Kaggle.
- **Kết quả đối chiếu — VERIFIED** Hai file điều khiển PID hiện tại có cùng nội dung với các phiên bản tham chiếu sau khi chuẩn hóa ký tự xuống dòng. Đã kiểm tra lại phép tính loss của năm kịch bản DEV-SMALL trong kết quả B, mean loss `pid_water` là 0,08769696. Safe V2 của nhóm có Public Score 0,07414.
- **Nhận xét** Nhóm có một bộ điều khiển chung để đo tác động của từng module. Điểm DEV-SMALL và Public Score được ghi theo từng tập đánh giá. Bản tổng hợp của B cung cấp mốc đối chiếu, receipt gốc và snapshot cấu hình từng lượt vẫn cần B bàn giao để kiểm tra sâu hơn.
- **Quyết định** Định danh code nền đang dùng tại `e5363a0` trong `configs/base_lock.yaml`, giữ nguyên các mã phiên bản lịch sử trong bằng chứng. Dùng Base này để dựng phần ghép module và khảo sát năm nhóm actuator của C. Việc giữ hay bỏ thuật toán cải tiến sẽ dựa trên thử nghiệm theo cặp đủ 8.640 bước trên DEV-SMALL.

## Ngày 30/11/2026 — Xây dựng nền ghép module điều khiển

- **Công việc đã thực hiện** Viết kiểm thử trước rồi xây dựng Composer để ghép Base và các module theo thứ tự A → C → B. Bổ sung Validator kiểm tra định dạng action, giới hạn giá trị và quyền điều khiển của từng thành viên.
- **Cơ sở thiết kế** A điều khiển van từng phòng, C điều chỉnh các mức đặt của thiết bị trung tâm và B điều khiển bật/tắt. Mỗi module nhận dữ liệu chỉ đọc rồi trả về action mới. Cách này giúp phát hiện việc sửa nhầm lệnh và giữ được đầu ra của Base khi tắt các cải tiến.
- **Kết quả kiểm thử — VERIFIED** 42 test mới đạt, bao gồm đủ tám tổ hợp bật/tắt module, kiểm tra sai quyền ghi, dữ liệu đầu vào bị sửa và reset trạng thái. Bộ test đã chạy lại đạt 240 test và 34 subtest, có 14 cảnh báo từ dependency. Test Git staging vẫn do thành viên C tự thực hiện theo quy trình đã thống nhất.
- **Kết quả chạy thử — VERIFIED** Chạy Composer trên simulator thực với cả ba module tắt, đủ 288 bước của `building_train_1/fairbanks_1`. Các lệnh đầu ra khớp từng byte với `pid_water` và việc reset tái tạo đúng trạng thái ban đầu của bộ điều khiển. Lượt này dùng để kiểm tra ghép nối và tính nhất quán của action.
- **Nhận xét** Nền ghép đã kiểm tra được thứ tự gọi module và phạm vi thay đổi action. Với áp suất, cần xác minh từng actuator trước khi cấp quyền ghi vì metadata còn gom cả field chưa nhận diện vào cùng một danh sách. Test tình huống B bật máy xác nhận các mức đặt continuous của C được giữ nguyên.
- **Quyết định** Dùng foundation này để tiếp nhận module theo cùng interface. Tiếp theo hoàn thiện C04 để có bảng actuator của C, phối hợp A bổ sung interface/reset và cùng B chốt mức đặt khi khởi động máy trước khi đo tổ hợp thuật toán thật.


## Ngày 01/12/2026 — Kiểm tra và củng cố nền tích hợp

- **Công việc đã thực hiện** Bổ sung các tình huống kiểm thử rồi hoàn thiện Composer và Validator. Tập trung vào metadata thiếu hoặc sai, module sửa nhầm lệnh, các mảng dùng chung bộ nhớ và trạng thái bộ điều khiển khi bắt đầu episode mới. Giữ nguyên PID-water làm Base, chưa thêm thuật toán tối ưu thiết bị trung tâm.
- **Kiến thức tìm hiểu** Hai biến có thể cùng tham chiếu một vùng nhớ: sửa action ở module sau có thể làm thay đổi dữ liệu của module trước. Vì vậy, mỗi module nhận bản sao chỉ đọc và phải trả về các mảng mới. PID còn lưu sai lệch tích lũy qua các bước; nếu tạo lại PID mỗi bước hoặc quên reset giữa các episode thì phép so sánh với Base sẽ sai. Composer gọi Base đúng một lần mỗi bước và tạo lại trạng thái khi reset. Ngữ cảnh truyền cho module do Composer tạo từ feature flags, không lấy thêm dữ liệu tùy ý từ bên ngoài.
- **Kết quả kiểm thử — VERIFIED** 81 test foundation đạt. Bộ regression đã chạy đạt 279 test và 34 subtest, có 14 cảnh báo từ thư viện; pytest ghi nhận 91,60 giây, thời gian wall của tiến trình là 93,294 giây. Test có thao tác Git trong repo tạm tiếp tục dành cho thành viên C tự thực hiện, chưa chạy lại trong lượt này. Không suy thời gian kiểm thử thành số giờ lao động cá nhân.
- **Thử nghiệm tính nhất quán — VERIFIED** So sánh hai instance PID-water độc lập: một instance chạy trực tiếp, một instance nằm trong Composer với A/B/C tắt. Mỗi trường hợp dùng hai episode, mỗi episode 32 observation tổng hợp liên tiếp; kiểm tra tòa nhà giả lập có 1 AHU/1 zone và 2 AHU/3 zone, cả thứ tự mapping ban đầu và xáo trộn. Action khớp từng byte ở mọi bước. Thử nghiệm này kiểm tra cách giữ và reset trạng thái, chưa đánh giá hiệu quả điều khiển trong simulator.
- **Nhận xét** Nền ghép đã phát hiện được các lỗi quan trọng về định dạng, quyền ghi và dữ liệu dùng chung. Kết quả hiện tại hỗ trợ việc tiếp nhận module theo cùng quy ước. Smoke simulator 288 bước ngày 30/11 thuộc bản code trước; chưa chạy lại smoke hoặc đánh giá đủ 8.640 bước với code ngày 01/12, nên chưa có kết luận cải thiện điểm.
- **Quyết định** Giữ thứ tự Base → A → C → B. Trình phần nền tích hợp để review trước khi chuyển sang Plant Audit/C05. A cần bàn giao module có copy action, reset và khai báo quyền ghi; B cần review cách đăng ký policy ghép trong runner; A/B/C cần thống nhất mức đặt khi bật máy. Chưa sửa thuật toán A/B, chưa sửa runner dùng chung và chưa cấp quyền áp suất khi chưa có mapping được đối chiếu.

Composer/Validator, kiểm thử và phần tổng hợp báo cáo được thực hiện với hỗ trợ Codex. Thành viên C cần đọc hiểu, kiểm tra và diễn đạt lại bằng lời của mình khi báo cáo, đồng thời giữ đúng nguồn PID-water kế thừa từ starter kit Apache-2.0. Hash nguồn và log chi tiết được lưu riêng trong bộ bằng chứng local.
