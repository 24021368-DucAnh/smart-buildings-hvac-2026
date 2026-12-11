# R07: unit, smoke và đối chứng với R04

**Full R07 đã audit VERIFIED / KEEP_R04:** loss tăng0.0458462%, khôngpromote. [Kết quả](research/nmindui_20261209/R07_RESULTS.md). R08candidate mới có [guide riêng](R08_KAGGLE_GUIDE.md), runtimeNOTRUN; R04 vẫn baseline. Các nhãn fullchưa chạy dưới đây là lịch sử.

**Cập nhật 11/12:** user báo unit57passed trong0.99s. Smoke Fairbanks288 hai arm đã SUCCEEDED_SMOKE, receipt/source/input bindings đã kiểm; R07 lowered5/13heatingsteps, error0. Mọi reward row occupancy0 nên không suy occupied comfort/gain. Code và gói CPU đã giao giữ nguyên, chuyển MODE=full; các nhãn unit/smoke NOT RUN dưới đây là lịch sử giao ban đầu. Full/Kaggle chưa chạy.

**IMPLEMENTED / TESTS AND EXPERIMENTS NOT RUN.** R04 giữ baseline. R07 chỉ giảm water target theo requested coil toàn building, không đổi AHU/VAV/current pump action tại cùng state. Trajectory tương lai có thể đổi; không có gain hoặc bảo đảm comfort/energy.

## 1. Unit trước

Mở terminal ở root checkout đã có source R07. Dùng môi trường dự án hiện có; nếu ở nơi khác, đặt `HVAC_PYTHON` tới interpreter. Không tự cài môi trường mới để chạy unit này.

```powershell
$py = $env:HVAC_PYTHON
if (-not $py) { $py = Join-Path (Get-Location).Path '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $py)) { throw 'Đặt HVAC_PYTHON tới interpreter của dự án.' }
& $py -B -m pytest -q -p no:cacheprovider tests/test_r07_water_reset.py tests/test_r07_packaging.py tests/test_nmindui_pressure_trim.py
```

Gửi output nếu fail; không bắt đầu full experiment khi test fail. Post-fix unit shadow trước đó chưa được báo không được tự ghi PASS từ các lượt chẩn đoán.

## 2. Smoke local R04/R07 — sau khi unit pass

```powershell
& $py -B -m team_tools.run_nmindui_r07 --steps 288 --scenario building_train_1/fairbanks_1 --experiment-prefix r07-smoke-20261211-01 --timeout-seconds 600 --max-wall-seconds 1200
```

Output `artifacts/nmindui-pressure/r07-smoke-20261211-01/`: xem `driver.json`, `report.json`, `index.json` và diagnostic từng arm. Mỗi run ID mới; giữ failed/timeout evidence, không overwrite. `SUCCEEDED_SMOKE` chỉ xác nhận workflow. Không có activation ở ngày đầu vẫn có thể báo insufficient opportunity; không gọi đó là gain hoặc hợp lệ để release. Muốn biết activation xem `r07_lowered_steps`, không dùng R04 trimmed_plans.

Không cần chạy lại shadow. Hai arm này chạy tuần tự, 1worker/thread, không retry. Ngân sách không là ETA.

## 3. Kaggle CPU đối chứng đầy đủ

Gói riêng gồm `kaggle-r07-cpu.ipynb`, `r07-source.zip.bin`, `manifest.json`, hướng dẫn. **Đây là notebook nghiên cứu, không phải notebook nộp leaderboard.**

1. Import notebook CPU. Tạo Dataset Private chứa đúng file `r07-source.zip.bin`, giữ tên/phần mở rộng; Add Input vào notebook.
2. CPU/Accelerator None, Internet ON để uv chuẩn bị Python3.12 và dependency pins. Setup dùng helper R04 đã sửa lỗi ensurepip.
3. Sau unit/smoke hợp lệ, giữ `MODE="full"`, chạy tất cả ô. Có thể dùng `preflight` cho workflow; không trộn kết quả hai mode.
4. Full = 5 ca × 2 policy × 8640 bước, 1800s/arm, 14400s driver budget. Setup có thời gian riêng; không có ETA chắc chắn. Không đổi roster/gate, không chạy candidate sweep hoặc song song nhiều worker.
5. Tải **r07-summary.json và r07-results.zip** ở link cuối hoặc Output/r07-...; tải notebook thôi là chưa đủ bằng chứng. Nếu lỗi, gửi cả summary/ZIP và dòng log cuối.

Full gates giữ ngưỡng gốc: mean loss giảm ít nhất0.1%; mỗi ca delta loss≤1e-7, delta weighted comfort≤1e-6; provenance hợp lệ. Activation phải là water reset thật. Thêm water_reset_contract: capture/metadata/bounds error0, không tăng water target và predicted nominal pressure sau encode không vượt9 quá tolerance1e-9. Đây là kiểm consistency model, không phải plant safety proof.

## 4. Audit sau khi tải raw results

```powershell
& $py -B -m team_tools.audit_r07_results --summary '<thu-muc-tai>/r07-summary.json' --results-zip '<thu-muc-tai>/r07-results.zip' --source-zip '<goi-goc>/r07-source.zip.bin' --package-manifest '<goi-goc>/manifest.json' --output artifacts/r07-kaggle-audit-01
```

Dùng package manifest gốc cạnh đúng notebook; thay các placeholder bằng đường dẫn thật. Auditor chỉ đọc raw exports, không simulator. Byte mismatch giữa summary tải riêng và ZIP phải điều tra/giữ failed receipt, không sửa checker. Kết quả nghiên cứu không tự ký G1/human release approval.

## 5. Notebook competition chuẩn bị hôm nay

`Team3_R07_M17_20261211.ipynb` ở gói milestone riêng, kèm manifest và `UPLOAD.md`, tự chứa4source controller và server adapter đã pin. Gắn **official competition data**, CPU, Internet OFF, Save & Run All để kiểm gateway. Chỉ user thao tác submit theo quota hiển thị. Notebook hiện **PREPARED_NOT_KAGGLE_VERIFIED**, score trống; không gọi là tốt hơn R04.

Chốt R07 chỉ khi full evidence đủ gates và team chọn release. Nếu không đủ thời gian/kết quả hoặc regression, chốt notebook R04. Không đợi nhiều vòng tuning để có một notebook trong hôm nay.

## Bản chất và nguồn

R07 đảo công thức pump từ controller: `Q/(COIL_WK*(Twater−Tsupply))`, dùng pressure9/safety1.03 và target332..350 có sẵn. Requested coil là plan output trước delivered clipping, bản thân đã bị giới hạn bởi dispatcher. Float32 command được kiểm qua đúng thứ tự normalizer và native float32 request; normalized code khác nhưng native value bằng nhau không tính activation. Không ghi hypothetical delivered heat vào observer. Tolerance1e-4 K chỉ cho precision của native target, không nới các gate loss/comfort.

SciSpace cung cấp bối cảnh/prior art về demand-based supply-temperature control, không xác nhận gas-boiler savings, công thức pressure9 hoặc gain ở cuộc thi. Không xem extraction là đọc toàn bộ PDF. Xem `team/report/R07_RESEARCH_AND_METHOD.md` và `R07_LITERATURE_20261211.json`.

Code kế thừa nmindui/starter kit có license/notice/provenance giữ nguyên. Team3 phát triển water-reset candidate, kiểm chứng và packaging với Codex hỗ trợ. Human hours chưa có log thì unknown.
