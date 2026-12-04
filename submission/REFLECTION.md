# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | CP5 span test ban đầu có precision thấp do PHONE regex nuốt dấu câu và bắt số trong mã ORD-...; sau khi siết boundary và separator, precision/recall đạt 1.0. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Stretch S1–S14 vẫn TODO/chưa triển khai; không suy diễn bonus stretch. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. | Có sử dụng trợ lý AI để phân tích lỗi, chỉnh file starter được phép và chạy kiểm thử; tự kiểm bằng pytest, run.py, evaluate.py, labkit và FROZEN.sha256. |
