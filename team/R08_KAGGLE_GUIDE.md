# R08 — Unit, smoke, Kaggle và notebook M18

**Cập nhật11/12:** userbáocontrollerunit59passed/1.80s. Actualsmoke288đãkiểmreceipt/source/input,capture/metadata/bounds0,raised0/13heating,alloccupancy0; INSUFFICIENT_OPPORTUNITY. UserchọnchạyfullKaggle; dùngđúnggóiCPUđãgiao,khôngcầnrebuild,khônglocalfulltrùng. CácnhãnNOTRUNbên dướilàlịchsử; full/gateway/scorevẫnchưakiểm.

**IMPLEMENTED / RUNTIME NOT RUN.** R04 vẫn baseline. R07 full đã VERIFIED nhưng kém0.0458462%, không promote. R08 là candidate riêng: tăng water target sớm khi current requested coils dự báo cần pressure>9 nếu nước nguội về target cũ. Không phải thuật toán tối ưu official reward hoặc bằng chứng đạt0.00938.

## 1. Unit do user chạy

Đứng ở root checkout branch `codex/r06-component-guard`, dùng Python dự án hiện có:

```powershell
$py = $env:HVAC_PYTHON
if (-not $py) { $py = Join-Path (Get-Location).Path '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $py)) { throw 'Đặt HVAC_PYTHON tới Python dự án hiện có.' }
& $py -B -m pytest -q -p no:cacheprovider tests/test_r08_anticipatory_boost.py tests/test_r08_packaging.py tests/test_nmindui_pressure_trim.py
```

Gửi output nếu fail; không chạy full khi unit fail. Agent không tự chạy suite mới, không cài dependency hoặc khởi động simulator. Unit không là leaderboard/full gain.

## 2. Smoke R04/R08

Sau khi unit pass:

```powershell
& $py -B -m team_tools.run_nmindui_r08 --steps 288 --scenario building_train_1/fairbanks_1 --experiment-prefix r08-smoke-20261211-01 --timeout-seconds 600 --max-wall-seconds 1200
```

Giữ nguyên output. `SUCCEEDED_SMOKE` chỉ là workflow. Xem `r08_raised_steps`, heating/idle/infeasible counts và capture/metadata/bound errors; không dùng R04 fan trim làm activation. `INSUFFICIENT_OPPORTUNITY` không là full no-op hoặc gain; gửi report/diagnostics để quyết định cần episode dài hơn hay chuyển full. Không chạy thêm nhiều vòng mù.

## 3. Kaggle CPU full đối chứng

Gói CPU riêng gồm `kaggle-r08-cpu.ipynb`, `r08-source.zip.bin`, `manifest.json`, guide. Notebook CPU là nghiên cứu, không phải file nộp leaderboard.

1. Tạo notebook Kaggle từ CPU `.ipynb`; attach Dataset Private chứa đúng `r08-source.zip.bin`.
2. CPU/Accelerator None, Internet ON, giữ `MODE="full"` sau khi unit/smoke hợp lệ. Giữ source manifest embedded, roster và gate gốc.
3. Full = năm ca × hai policy ×8640 bước,1worker/thread,1800s/arm,14400s driver budget; setup có thời gian riêng, không ETA chắc chắn.
4. Tải **r08-summary.json** và **r08-results.zip** từ links cuối hoặc Output/r08-...; notebook download không thay raw results. Giữ bytes nguyên bản và failed receipts.

## 4. Audit kết quả

```powershell
& $py -B -m team_tools.audit_r08_results --summary '<download>/r08-summary.json' --results-zip '<download>/r08-results.zip' --source-zip '<original-package>/r08-source.zip.bin' --package-manifest '<original-package>/manifest.json' --output artifacts/r08-kaggle-audit-01
```

Thay placeholders, dùng output mới. Auditor pin source/inputs/raw receipts và source-bound R08 review precondition. Không sửa checker nếu byte mismatch. Giữ gate: gain>=0.1%, mỗi ca delta loss<=1e-7, comfort<=1e-6, raised activation, provenance và anticipatory_boost_contract. Không lấy R07 làm baseline.

## 5. Competition M18 — tách biệt

`Team3_R08_M18_20261211.ipynb` là notebook competition tự chứa, CPU/Internet OFF, attach official competition data. Nó được chuẩn bị cho mốc controller này theo yêu cầu user, **PREPARED_NOT_KAGGLE_VERIFIED**, không score/gain. Chỉ user kiểm gateway/submit theo quota hiển thị; không tự thay R04 đã có bằng chứng bằng M18 trước full review.

Mốc đề xuất: không mở full mới sau17:30; freeze23:00 và chốt trước23:59 ngày11/12 giờ Việt Nam. Nếu không đủ evidence hoặc R08 thua thì dùng R04. Không nới gate hoặc claim0.00938 từ DEV.

Đọc [phương pháp và đóng góp A/B/C](report/R08_METHOD_AND_ABLATION.md). Source/AI/license được ghi trong manifests/NOTICE; human hours unknown.


Công cụ offline sau khi full về: [unit/audit/report/windows và quyết định A/B/C](report/C_R08_RESULTS_PLAYBOOK.md). Các module này ở checkout mới, không yêu cầu rebuild source ZIP/M18 đã giao; unit của tools vẫn NOT RUN.
