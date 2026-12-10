# R06: công việc độc lập trong lúc chờ Kaggle

User giao tiếp tục A/B/C, giữ nguyên controller và payload đang chạy. Phạm vi là công cụ offline và tài liệu, không đổi thuật toán, scoring runner, auditor đang có hoặc thresholds.

## Thiết kế đã chọn
A: tài liệu tính tay chứng minh quan hệ proxy, chỉ rõ thứ gì không được bảo đảm, liên kết fixtures hiện có. B: report_r06_results.py đọc audit R06 đã VERIFIED, kiểm lại5ca/10arms/8640steps/provenance/weighted decomposition và đúng7gate; xuất JSON/Markdown/CSV/PNG và hash manifest, whitelist dữ liệu portable. Tái dùng các validator/plot functions đã có của reporter R05 bằng context profile có finally; không sửa reporter R05 hoặc source đang chấm. C: checklist nhận/tải/audit/report và kịch bản thuyết trình ba nhánh kết quả; notebook checkpoint M15 giữ y nguyên control M14.

Đầu vào duy nhất reporter là audit.json do audit_r06_results tạo; không chạy simulator/Kaggle và không nhận summary như audit. Reporter kiểm tính nhất quán của record, không tự xác thực raw ZIP; provenance đến từ auditor trước đó. Chỉ một CLI tuần tự, context globals không dùng đồng thời đa luồng.

Counter bảng: rank_evaluations,rank_changed,r06_unrestricted_changes,r06_rejected_proposals,r06_eligible_alternatives,r06_off_kept và4max increase. Accepted và rejected_proposals có thể cùng xảy ra ở một lần chọn (loại unrestricted nhưng nhận row khác), không cộng thành partition. Không suy net savings từ modeled fan saved của mỗi policy.

Không có kết quả R06 ở thời điểm soạn. Mọi ví dụ/test là synthetic, không xuất như actual evidence. New tests do user chạy; RED/GREEN NOT RUN theo quy ước. Controller/payload/source c5cdc33 phải giữ hash; old tests/reporters không sửa. Không merge main hoặc auto submit.

## Acceptance
Unit fixtures kiểm valid/negative/no-op audit, thiếu/sai gate, count/type/NaN, per-zone diagnostics, nguồn/schema, input mutation/global restore, portable export và refusal overwrite. Static parse/hash và independent source review trước push; runtime/fresh-clone tests giao user. Notion cùng root mở rộng mục work-in-progress, log commit/hashes và file tiếp theo.
