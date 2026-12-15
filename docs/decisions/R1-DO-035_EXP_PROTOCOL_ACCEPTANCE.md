# R1-DO-035 — Chấp nhận Exploratory Protocol v1.1 có điều kiện

**Clarification:** R1-DO-036 (authorization triển khai EXP-010)
**Protocol:** `docs/research/exploratory/RESEARCH_PROTOCOL.md` v1.1
**SHA-256 đã chấp nhận:** `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907`

Decision Owner chấp nhận protocol `ACCEPTED_WITH_CONDITIONS`. R1-DO-036 chính thức cho phép ghi nhận quyết định và triển khai EXP-010. Nội dung protocol và implementation plan đã khóa, không sửa trong phạm vi này.

## Điều kiện downstream

1. EXP-060 chỉ triển khai engine và kiểm thử; không xem kết quả backtest thực trước EXP-090 QA.
2. Không đánh đồng verified session closures với missing-data gaps khi kiểm tra D1.
3. Exploratory Protocol được ưu tiên đối với các ngoại lệ execution của nghiên cứu riêng; không tuyên bố tương đương R1.

Acquisition 30 archive tháng thuộc EXP-020, không phải tiêu chí nghiệm thu EXP-010. EXP-010 không tải thêm archive, không commit raw data, không chạy backtest hoặc mở DEV/HOLDOUT. Trạng thái bàn giao của EXP-010 là `READY_FOR_REVIEW` để independent QA.
