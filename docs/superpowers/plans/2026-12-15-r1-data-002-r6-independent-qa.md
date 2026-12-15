# R1-DATA-002-R6 Independent QA Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kiểm toán độc lập pipeline và báo cáo bằng chứng cho Decision Owner tại candidate khóa.

**Architecture:** Đối chiếu tài liệu thẩm quyền và toàn bộ diff từ base; dùng oracle độc lập và fixture tổng hợp để kiểm chứng hành vi, sau đó chạy regression, CLI và đối chiếu SHA. Không thay production implementation; kết quả được phân biệt với Data Readiness thực tế.

**Tech Stack:** Python, pytest, Git, PowerShell; MQL5 chỉ review tĩnh.

**Spec:** `docs/research/R1_MASTER_IMPLEMENTATION_PLAN.md`, `docs/research/R1_TASK_BREAKDOWN.md`, `docs/research/R1_PREREGISTRATION.md`, các manifest và `docs/reviews/R1-DATA-002-R1_REMEDIATION_REPORT.md` đến `R1-DATA-002-R6_REMEDIATION_REPORT.md`.

## Global Constraints

- Target `f3e73a4e64ce90d2af42b118bb506a37519a1c23`; base `3b6e962f809cf2669a9d137dea5d9bfcd8ec6a26`.
- Không sửa production, baseline, preset; không full acquisition, cấp phép M1 hoặc mở DEV/HOLDOUT.
- Không tự đóng finding; phân biệt kiểm thử synthetic với broker evidence và MQL5 runtime.
- Chỉ ghi dữ liệu tổng hợp, bằng chứng đã ẩn danh; kiểm tra Git trước commit và push nhánh research được chỉ định.

## Review Focus

- Lịch phiên và đóng sớm: vector độc lập so phiên NY theo DST, Sunday và early close với authority thực tế được kiểm chứng.
- OHLC ngoài phiên: đưa giá cực trị ngoài phiên vào fixture và đối chiếu D1/ATR với oracle loại bỏ các điểm đó.
- Trust boundary: authority giả, root lồng trong data, symlink/path traversal, hash đúng nhưng nội dung sai phải không chứng nhận broker.
- PIT và dữ liệu biên: event biết sau decision, boundary đóng, thiếu ngày và sửa hồi tố phải bị phát hiện.
- Resume và integrity: metadata xung đột, file cắt/sai count hoặc hash, partition thiếu phải fail closed mà không sửa snapshot cũ.

### Task 1: Ma trận thẩm quyền và diff

**Files:** Read các spec, manifest, báo cáo R1–R6, `tools/r1_data_validator.py`, `tools/r1_mt5_data_export.py`, `tools/mql5/R1_ExportEconomicCalendar.mq5`; create `docs/reviews/R1-DATA-002-R6_QA_REPORT.md`.

**Interfaces:** Consumes candidate và base Git; produces acceptance matrix cho F08–F16, PLAN-F01–04, R2–R6 và original criteria, mỗi dòng có nguồn, bằng chứng và trạng thái.

- [ ] Đọc tài liệu thẩm quyền, sáu remediation report và diff base→candidate; ghi claim và điều kiện nghiệm thu.
- [ ] Truy vết mỗi claim đến code và kiểm thử; ghi `NOT VERIFIED` nếu chưa có bằng chứng độc lập.

### Task 2: Golden vectors và adversarial QA

**Files:** Create `tests/test_r1_data_r6_independent_qa.py` và fixture tổng hợp cần thiết trong `tests/fixtures/`.

**Interfaces:** Consumes public CLI và các hàm validator/exporter liên quan; produces assertions độc lập với test producer.

- [ ] Viết vector timestamp UTC/DST, ngày phiên NY, 100 D1/200 M15, Wilder ATR và prevClose; tính kỳ vọng riêng từ đặc tả.
- [ ] Kiểm tra phiên, early-close evidence và OHLC ngoài phiên, gồm positive control và biến thể phá từng điều kiện.
- [ ] Kiểm tra calendar PIT, historical cost, M1 authorization, provenance và authority trust boundary bằng evidence tổng hợp có hash.
- [ ] Kiểm tra integrity, count, missing partition, malformed CSV, kết hợp lỗi và resume không sửa bytes/metadata.
- [ ] Chạy các test độc lập, lưu output và ghi mọi failure có thể tái hiện, không sửa production.

### Task 3: Regression, CLI, baseline và bàn giao

**Files:** Create `docs/reviews/R1-DATA-002-R6_QA_REPORT.md` và evidence ẩn danh; modify `CHANGELOG.md`.

**Interfaces:** Consumes kết quả Task 1–2; produces verdict trong tập được giao, target SHA, evidence SHA và acceptance matrix.

- [ ] Chạy `python -B -m pytest -q -p no:cacheprovider tests/`; lưu exit code và kết quả thực tế.
- [ ] Chạy validator CLI end-to-end với synthetic positive control và các đầu vào thiếu/sai authority; đối chiếu exit code, verdict và lý do.
- [ ] Tính SHA-256 độc lập cho ba baseline và preregistration, so với nguồn khóa; tách MQL5 static khỏi compile/runtime.
- [ ] Hoàn thiện báo cáo, severity, giới hạn, provenance và verdict; ghi changelog và evidence hash.
- [ ] Kiểm `git status`, `git add --dry-run -A`, ignore và staged diff; commit đúng artifacts, push research branch và xác minh SHA từ remote.
