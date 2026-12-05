# Minh chứng kiểm thử Chương 5

Chạy ngày 05/12/2026 trên Windows với Python 3.12.9, MySQL Server 8.0.46 và MySQL Connector/Python 9.5.0. Hai bảng đích trống trước lần 1. Lần 2 dùng cùng CSV, bảng nguồn, cấu hình và cơ sở dữ liệu đích.

| Chỉ tiêu đo được | Lần 1 | Lần 2 |
|---|---:|---:|
| Mã lần chạy | 20261205_213943_463069 | 20261205_213944_635878 |
| Dòng raw sinh viên / thanh toán | 30 / 30 | 30 / 30 |
| Dòng clean sinh viên / thanh toán | 26 / 25 | 26 / 25 |
| Dòng bị loại (trùng dư / sai) | 9 (4 / 5) | 9 (4 / 5) |
| Bản ghi thêm mới | 51 | 0 |
| Bản ghi cập nhật | 0 | 0 |
| Bản ghi giữ nguyên | 0 | 51 |
| Số dòng đích students / payments | 26 / 25 | 26 / 25 |
| Giao dịch của SV001 | GD001, GD002 | GD001, GD002 |
| Tổng học phí của SV001 | 800.000 đồng | 800.000 đồng |
| Số khóa giao dịch bị trùng ở đích | 0 | 0 |

## Đối chiếu ca thử

- **T01 – Chuẩn hóa**. Mã `" sv001 "` trong raw được chuẩn hóa thành `SV001`. Ngày của GD001 chuyển từ `15/09/2026` sang `2026-09-15`.
- **T02 – Lỗi đầu vào**. Ghi 5 dòng sai vào `rejected.csv`, có nguồn, số dòng, mã bản ghi và lý do.
- **T03 – Trùng trong lô**. Loại 4 bản sao dư. Đích giữ GD001 và GD002 của SV001.
- **T04 – Nạp lần đầu**. Thêm 26 hồ sơ sinh viên và 25 giao dịch. Kết quả SQL xác nhận đúng số dòng.
- **T05 – Chạy lại**. Thêm 0, sửa 0, giữ nguyên 51 bản ghi. Hai kết quả truy vấn của SV001 giống nhau và đều có tổng 800.000 đồng.

Kết quả xác nhận tính lũy đẳng khi chạy lại trên cùng bộ nguồn. Ca T06 cần một lần thử riêng với dữ liệu nguồn đã thay đổi.

Bộ minh chứng đính kèm chứa các thư mục `lan-1/` và `lan-2/`. Mỗi thư mục có `summary.json`, `sql-verify.tsv`, `rejected.csv`, hai tệp raw và hai tệp clean.
