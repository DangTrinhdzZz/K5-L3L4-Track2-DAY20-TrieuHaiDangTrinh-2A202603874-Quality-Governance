# Báo cáo công bố orders

Trả lời năm câu R7 bằng kết quả của chính lần chạy đã nộp. Mỗi câu 3–6 câu văn, toàn báo cáo tối đa 2 trang. Nêu số đo hoặc ID, đường dẫn và cơ chế tạo kết quả.

Giữ các tiêu đề và viết câu trả lời ngay dưới dòng nguồn số liệu.

## R1 · Chất lượng và đối soát

Trên dữ liệu tích hợp, từng chiều có bao nhiêu đơn vị lỗi và action nào được áp dụng? Rule nào dùng `WARN` thay cho `HOLD`, và điều gì xảy ra nếu đổi mức? Vì sao Gold so theo nhóm? Dẫn chênh lệch O-1042.

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Trên dữ liệu tích hợp, Q01 (Accuracy) phát hiện 32/4.054 đơn vị lỗi và Q02 (Consistency) phát hiện 8/2.000 đơn vị lỗi, cả hai đều áp dụng HOLD; Q03 (Completeness) có 9/4.252 lỗi và Q04 (Validity) có 27/4.252 lỗi, áp dụng QUARANTINE. Q05 (Uniqueness) phát hiện 162/4.090 khóa trùng lặp và áp dụng WARN, trong khi Q06 (Timeliness) có 60/4.252 đơn vị lỗi nhưng vẫn PASS do tỷ lệ đạt 98,59%, cao hơn ngưỡng 95%. Q05 sử dụng WARN vì các sự kiện phát lại có thể được xử lý bằng cơ chế deduplication tại Silver; nếu chuyển sang HOLD, lỗi trùng lặp sẽ trở thành điều kiện chặn công bố, làm giảm tính sẵn sàng của pipeline. Gold đối soát theo từng nhóm cutoff, ngày đơn hàng, khu vực và đơn vị tiền tệ để tránh trường hợp sai lệch giữa các nhóm triệt tiêu lẫn nhau khi chỉ so sánh tổng toàn bảng. Trong ca HOLD, đơn O-1042 có giá trị đúng tại Silver là 240.000 VND nhưng Gold candidate ghi nhận 480.000 VND, tạo chênh lệch 240.000 VND và khiến hệ thống không công bố phiên bản mới. Sau recovery, pipeline công bố thành công Gold với 1.630 dòng và tổng giá trị 358.429.000 VND.

## R2 · Nguồn đối chứng

Chỉ ra một đơn cụ thể bị Q01 bắt nhưng qua Q04. Vì sao validity chưa đủ để bảo đảm accuracy và hệ thật cần nguồn đối chứng gì?

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

Đơn O-00073 với source_seq = 2 xuất hiện trong danh sách đơn vị lỗi của Q01 do không đáp ứng điều kiện đối soát với nguồn thanh toán. Q04 kiểm tra tính hợp lệ của kiểu dữ liệu, miền giá trị và trạng thái đơn hàng, trong khi Q01 kiểm tra sự phù hợp giữa giá trị ghi nhận và nguồn đối chứng độc lập. Vì vậy, một số tiền có kiểu số nguyên và không âm vẫn có thể hợp lệ về mặt cấu trúc nhưng không chính xác về mặt nghiệp vụ. Trong bài lab, Q01 sử dụng `payments_ledger.csv` để đối chiếu số tiền thông qua khóa `(order_id, source_seq)`. Trong hệ thống thực tế, nguồn đối chứng nên đến từ sổ cái thanh toán, hệ thống kế toán hoặc dữ liệu giao dịch đã được xác nhận độc lập, thay vì sử dụng chính dữ liệu đang được kiểm tra.

## R3 · Hợp đồng và RACI

Giải thích ba kết quả bằng reason trong JUnit. Đề xuất version, thời gian giữ song song hai cột và người duyệt khi đổi `status` sang `order_status`. Ghi một dòng RACI từ ownership, có đúng một A. Nếu làm S2, đối chiếu với datacontract-cli.

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`.

Ba kết quả của Contract CI lần lượt là BREAKING_REQUIRES_MAJOR, MISSING_CONSUMER_APPROVAL và MIGRATION_VERIFIED, tương ứng với việc chặn thay đổi phá vỡ tương thích nhưng chưa tăng major version, chặn thay đổi chưa được consumer phê duyệt và chấp nhận migration đã được xác minh. Việc đổi tên `status` thành `order_status` là breaking change vì các consumer đang sử dụng tên cột cũ có thể không tiếp tục hoạt động, do đó phiên bản đề xuất là 2.0.0. Đề xuất duy trì song song hai cột trong 30 ngày để các consumer cập nhật truy vấn, kiểm thử và xác nhận khả năng tương thích trước khi loại bỏ cột cũ. Ba consumer cần phê duyệt gồm `revenue_dashboard`, `cancel_training_set` và `orders_agent`, với sự phê duyệt gắn với phiên bản và checksum của hợp đồng mới. Theo `contracts/ownership.yaml`, RACI cho thay đổi hợp đồng là A: `orders_owner`; R: `orders_steward`, `platform_custodian`; C: `privacy_officer` và ba consumer liên quan. S2 chưa được triển khai nên chưa có kết quả đối chiếu độc lập với datacontract-cli.

## R4 · Lineage và độ phủ

Nêu run ID thật của `normalize_orders` và đường tới `serving.orders_agent/order_status`. Coverage 2/3 cho phép kết luận gì về view và cần sự kiện nào để xác nhận?

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Job `normalize_orders` có run ID `7924f02e-8cad-5692-bb04-7b3993fccb16`, được ghi nhận bằng cặp sự kiện START và COMPLETE trong `results/lineage/deck/events.jsonl`. Đường lineage dự kiến là `source.orders/status` → `bronze.order_events/after.status` → `silver.orders/status` → `serving.orders_agent/order_status`. Với coverage 2/3, hệ thống xác nhận được ảnh hưởng từ Bronze đến Silver và serving view, nhưng chỉ kết luận POSSIBLE_IMPACT khi truy vết từ source do chưa quan sát được cạnh source-to-Bronze. Để xác nhận toàn bộ đường truyền ảnh hưởng, cần bổ sung sự kiện COMPLETE thuộc một run hợp lệ, chứa column lineage từ `source.orders/status` đến `bronze.order_events/after.status`. Kết quả full lineage đạt coverage 3/3, cho phép xác nhận ảnh hưởng trên toàn bộ đường lineage thay vì chỉ dự đoán dựa trên các cạnh kỳ vọng.

## R5 · Quyền đọc và lưu giữ

Đối chiếu một allow và một deny theo request ID. Nêu một ca detector báo nhầm hoặc bỏ sót, hoặc ghi rõ kết quả quan sát nếu không có lỗi. Nhãn hợp đồng bảo vệ gì khi detector bỏ sót? Dựa trên Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP, trường nào cần bảo vệ, view đáp ứng đến đâu và đề xuất giữ quarantine bao lâu? Dẫn điều khoản theo [LEGAL_NOTES](../docs/LEGAL_NOTES.md).

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

Request `req-01` của `agent_north` được ALLOW với reason ALLOW_REGION và trả về một dòng dữ liệu tại NORTH, trong khi `req-03` của cùng principal bị DENY với reason REGION_DENIED khi yêu cầu dữ liệu SOUTH, trả về 0 dòng và không thực hiện SQL. Detector trong lần chạy cuối đạt Precision = 1.0 và Recall = 1.0, không ghi nhận lỗi nhận diện trên tập đánh giá công khai, nhưng nhãn phân loại trong hợp đồng ODCS vẫn cần thiết để duy trì kiểm soát đối với các cột đã biết chứa dữ liệu cá nhân khi detector bỏ sót. Theo Điều 2 khoản 1, 11 của Luật 91/2025/QH15 và Điều 3 khoản 1, 7, 11 của Nghị định 356/2025/NĐ-CP, các trường họ tên, email, số điện thoại, số định danh cá nhân và `customer_id` có khả năng liên kết với hồ sơ cá nhân cần được xem xét bảo vệ. Serving view thực hiện giới hạn cột, che email, loại bỏ hoặc che thông tin cá nhân trong ghi chú và lọc dữ liệu theo vùng, nhưng masking không đồng nghĩa với khử nhận dạng hoàn toàn vì dữ liệu vẫn có thể được liên kết với nguồn khác. Căn cứ Điều 3 khoản 2–4 và Điều 14 khoản 1, 3 của Luật 91/2025/QH15 cùng Điều 9 khoản 2 điểm b–c của Nghị định 356/2025/NĐ-CP, đề xuất lưu quarantine tối đa 30 ngày để phục vụ đối soát, điều tra lỗi và phát lại dữ liệu, đồng thời xóa sớm khi hoàn thành mục đích xử lý. Thời hạn 30 ngày là đề xuất vận hành của bài lab, không phải thời hạn bắt buộc chung theo pháp luật; trường hợp legal hold cần ghi nhận lý do, người phê duyệt và đánh giá lại điều kiện lưu giữ.