# R1-DATA-002-R7 Independent QA Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to execute the steps below in this session.

**Goal:** Kiểm toán độc lập bản sửa QA-F01–F07 tại target R7 và bàn giao verdict P01.

**Architecture:** Đọc diff, đối chiếu đặc tả và chạy vector đối nghịch trên dữ liệu tổng hợp. Kiểm tra regression và SHA trước khi ghi báo cáo và đẩy nhánh research.

**Tech Stack:** Python, pytest, Git, PowerShell.

**Spec:** `docs/reviews/R1-DATA-002-R6_QA_REPORT.md`, `docs/reviews/R1-DATA-002-R7_REMEDIATION_REPORT.md`, `docs/research/R1_MASTER_IMPLEMENTATION_PLAN.md`, `docs/research/R1_TASK_BREAKDOWN.md`, `docs/research/R1_PREREGISTRATION.md`.

## Global Constraints

- Target `faecc3ac7197615102087ac5c9f64ae3148778ff`, nhánh `research/r1-xauusd-quant-to-bot`.
- Giữ nguyên production, baseline và authority nghiên cứu. Không mở gate, DEV hoặc HOLDOUT.
- Chỉ sử dụng dữ liệu tổng hợp và bằng chứng đã loại thông tin riêng tư.

## Review Focus

- Ngày đóng sớm vẫn cần đủ dữ liệu đến thời điểm đóng và quote thoát đúng quy tắc.
- Evidence khác kỳ hoặc thiếu identity không xác nhận được lịch sử.
- Fetch accounting thiếu hoặc lý do lọc vô hiệu phải bị phát hiện.
- M1 cần quyết định DO tin cậy và spread có nguồn, kỳ, số mẫu thực.
- CLI exporter cần ràng buộc authority trước khi ghi và resume.

### Task 1 — Đối chiếu mã và thẩm quyền

- [x] Đọc báo cáo R6/R7, đặc tả và diff tại target.
- [x] Kiểm tra đường dẫn tin cậy và điều kiện PASS của từng finding.

### Task 2 — Test độc lập

- [x] Tạo `tests/test_r1_data_r7_independent_qa.py` với ca biên và evidence đối nghịch.
- [x] Chạy test độc lập và toàn bộ regression, lưu kết quả đã loại thông tin riêng tư.

### Task 3 — Bàn giao

- [x] Kiểm tra SHA baseline, diff và Git status.
- [x] Ghi `docs/reviews/R1-DATA-002-R7_QA_REPORT.md` và changelog, ghi rõ giới hạn.
- [x] Commit, push đúng nhánh và xác minh SHA remote.
