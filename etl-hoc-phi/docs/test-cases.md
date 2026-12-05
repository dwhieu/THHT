# Dòng lỗi và bản sao trong bộ dữ liệu TV1

Hai nguồn có 30 bản ghi sinh viên và 30 giao dịch. `source_row` trong CSV được tính từ 1 sau hàng tiêu đề. Với MySQL, `source_row` là khóa của dòng trong bảng `payments_raw`. Các số dòng dưới đây trỏ vào cột `source_row` tương ứng trong hai tệp raw.

| Nguồn | source_row | Mã | Dữ liệu thử | Kết quả kỳ vọng |
|---|---:|---|---|---|
| Sinh viên | 6 | *(trống)* | `ma_sv` rỗng | `MISSING_STUDENT_ID` |
| Sinh viên | 7 | SV006 | Ngày sinh `31/02/2026` | `INVALID_BIRTH_DATE` |
| Sinh viên | 8 | SV001 | Trùng hồ sơ ở dòng 1 sau khi chuẩn hóa mã | `DUPLICATE_STUDENT_ID` |
| Sinh viên | 30 | SV002 | Trùng hồ sơ ở dòng 2 | `DUPLICATE_STUDENT_ID` |
| Thanh toán | 6 | GD001 | Cùng SV001, ngày thu và số tiền 500.000 đồng với dòng 1 | `DUPLICATE_PAYMENT_ID` |
| Thanh toán | 7 | GD006 | `so_tien = -100000` | `INVALID_AMOUNT` |
| Thanh toán | 8 | GD007 | Ngày thu `31/02/2026` | `INVALID_PAID_DATE` |
| Thanh toán | 9 | GD008 | Giao dịch tham chiếu đến `SV999` | `UNKNOWN_STUDENT_ID` |
| Thanh toán | 30 | GD003 | Cùng sinh viên, ngày thu và số tiền với dòng 3 | `DUPLICATE_PAYMENT_ID` |

Hai bản sao giao dịch giữ cùng số tiền với bản gốc. Ca cùng `ma_gd` nhưng khác số tiền là ca xung đột riêng. Nếu thêm ca đó để thử, thực hiện trên một bản sao của bộ dữ liệu và kỳ vọng mã `CONFLICTING_KEY` cho tất cả dòng trong nhóm khóa bị xung đột.

| Chỉ tiêu | Sinh viên | Thanh toán | Tổng |
|---|---:|---:|---:|
| Đầu vào | 30 | 30 | 60 |
| Sau Transform | 26 | 25 | 51 |
| Bản sao dư | 2 | 2 | 4 |
| Dòng sai | 2 | 3 | 5 |

CSV ghi mã ở dòng 1 là `' sv001 '`. Sau chuẩn hóa, `SV001` có GD001 và GD002 với tổng 500.000 + 300.000 = **800.000 đồng**. Nếu cộng thêm bản sao GD001 ở dòng 6, tổng sẽ thành 1.300.000 đồng.
