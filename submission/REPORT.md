# Báo cáo công bố orders

Trả lời năm câu R7 bằng kết quả của chính lần chạy đã nộp. Mỗi câu 3–6 câu văn, toàn báo cáo tối đa 2 trang. Nêu số đo hoặc ID, đường dẫn và cơ chế tạo kết quả.

Giữ các tiêu đề và viết câu trả lời ngay dưới dòng nguồn số liệu.

## R1 · Chất lượng và đối soát

Trên dữ liệu tích hợp, từng chiều có bao nhiêu đơn vị lỗi và action nào được áp dụng? Rule nào dùng `WARN` thay cho `HOLD`, và điều gì xảy ra nếu đổi mức? Vì sao Gold so theo nhóm? Dẫn chênh lệch O-1042.

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Tích hợp có 32 lỗi Q01, 8 lỗi Q02, 9 lỗi Q03, 27 lỗi Q04, 162 lỗi Q05 và 60 lỗi Q06. Q01/Q02 là ERROR nên action HOLD; Q03/Q04 là QUARANTINE; Q05 chỉ WARN; Q06 đạt ngưỡng 95%. Gold đối soát theo nhóm; ca HOLD cho thấy O-1042 lệch 240.000 VND ở Silver so với 480.000 VND ở candidate. Sau recovery, Gold publish 1.630 dòng, 358.429.000 VND.

## R2 · Nguồn đối chứng

Chỉ ra một đơn cụ thể bị Q01 bắt nhưng qua Q04. Vì sao validity chưa đủ để bảo đảm accuracy và hệ thật cần nguồn đối chứng gì?

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

O-00073/2 bị Q01 vì ledger không khớp, dù Q04 không nhất thiết báo lỗi vì validity chỉ kiểm tra kiểu và miền giá trị. Accuracy cần nguồn độc lập `payments_ledger.csv` với cùng `(order_id, source_seq)` và amount.

## R3 · Hợp đồng và RACI

Giải thích ba kết quả bằng reason trong JUnit. Đề xuất version, thời gian giữ song song hai cột và người duyệt khi đổi `status` sang `order_status`. Ghi một dòng RACI từ ownership, có đúng một A. Nếu làm S2, đối chiếu với datacontract-cli.

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`.

CI lần lượt cho `BREAKING_REQUIRES_MAJOR`, `MISSING_CONSUMER_APPROVAL` và `MIGRATION_VERIFIED`. Đổi `status` thành `order_status` cần major 2.0.0; `orders_owner` là A, `orders_steward` và `platform_custodian` là R, `privacy_officer` là C.

## R4 · Lineage và độ phủ

Nêu run ID thật của `normalize_orders` và đường tới `serving.orders_agent/order_status`. Coverage 2/3 cho phép kết luận gì về view và cần sự kiện nào để xác nhận?

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Run normalize được ghi trong deck events; coverage 2/3 chỉ cho phép kết luận POSSIBLE_IMPACT trên cạnh còn thiếu. Cần event COMPLETE có column lineage của cạnh đó để xác nhận; full đạt 3/3.

## R5 · Quyền đọc và lưu giữ

Đối chiếu một allow và một deny theo request ID. Nêu một ca detector báo nhầm hoặc bỏ sót, hoặc ghi rõ kết quả quan sát nếu không có lỗi. Nhãn hợp đồng bảo vệ gì khi detector bỏ sót? Dựa trên Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP, trường nào cần bảo vệ, view đáp ứng đến đâu và đề xuất giữ quarantine bao lâu? Dẫn điều khoản theo [LEGAL_NOTES](../docs/LEGAL_NOTES.md).

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` ALLOW ở NORTH, `req-03` DENY vì khác vùng; deny có 0 SQL call. Detector đạt precision/recall 1.0. Email, phone, national_id và customer_id được bảo vệ; view mask/lọc vùng. Theo LEGAL_NOTES, quarantine đề xuất 30 ngày, xóa sớm khi hết mục đích và legal hold cần lý do/người duyệt.
