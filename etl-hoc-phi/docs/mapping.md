# Quy tắc ánh xạ và biến đổi dữ liệu (`docs/mapping.md`)

Tài liệu thống nhất chuẩn đầu vào, đầu ra, quy tắc làm sạch, thứ tự kiểm tra lỗi và cấu trúc thống kê trả về của mô-đun `etl/transform.py`.

---

## 1. Tệp đầu vào và đầu ra (CSV UTF-8, có hàng tiêu đề)

| Vai trò | Đường dẫn tương đối | Thứ tự cột |
| --- | --- | --- |
| Đầu vào (Extract) | `raw/students.csv` | `source_row, ma_sv, ho_ten, ngay_sinh` |
| Đầu vào (Extract) | `raw/payments.csv` | `source_row, ma_gd, ma_sv, ngay_thu, so_tien` |
| Đầu ra sạch (Load) | `clean/students.csv` | `student_id, full_name, birth_date` |
| Đầu ra sạch (Load) | `clean/payments.csv` | `payment_id, student_id, paid_date, amount_vnd` |
| Nhật ký loại (Log) | `rejected.csv` | `source, source_row, record_key, reason` |

---

## 2. Bảng ánh xạ 7 trường nghiệp vụ (khớp `sql/02_target.sql`)

| Trường nguồn | Bảng & trường đích | Kiểu đích | Quy tắc chuẩn hóa & ví dụ | Xử lý khi sai |
| --- | --- | --- | --- | --- |
| `CSV.ma_sv` | `students.student_id` | `VARCHAR(20)` | Bỏ khoảng trắng hai đầu, viết hoa (`" sv001 "` → `SV001`). | Loại nếu rỗng (`MISSING_STUDENT_ID`) hoặc `> 20` ký tự (`STUDENT_ID_TOO_LONG`). |
| `CSV.ho_ten` | `students.full_name` | `VARCHAR(150)` | Gộp khoảng trắng thừa, giữ dấu tiếng Việt (`"  Lê   Minh  An "` → `"Lê Minh An"`). | Loại nếu rỗng (`MISSING_FULL_NAME`) hoặc `> 150` ký tự (`FULL_NAME_TOO_LONG`). |
| `CSV.ngay_sinh` | `students.birth_date` | `DATE` | Nhận `DD/MM/YYYY` hoặc `YYYY-MM-DD`; xuất `YYYY-MM-DD` (`17/04/2006` → `2006-04-17`). | Loại nếu rỗng, sai mẫu hoặc ngày không tồn tại (`INVALID_BIRTH_DATE`). |
| `MySQL.ma_gd` | `payments.payment_id` | `VARCHAR(20)` | Bỏ khoảng trắng hai đầu, viết hoa (`" gd001 "` → `GD001`). | Loại nếu rỗng (`MISSING_PAYMENT_ID`) hoặc `> 20` ký tự (`PAYMENT_ID_TOO_LONG`). |
| `MySQL.ma_sv` | `payments.student_id` | `VARCHAR(20)` | Chuẩn hóa như `CSV.ma_sv`; kiểm tra tồn tại trong tập sinh viên sạch. | Loại nếu rỗng/quá dài (`MISSING_STUDENT_ID` / `STUDENT_ID_TOO_LONG`) hoặc vắng ở `clean/students.csv` (`UNKNOWN_STUDENT_ID`). |
| `MySQL.ngay_thu` | `payments.paid_date` | `DATE` | Nhận `DD/MM/YYYY` hoặc `YYYY-MM-DD`; xuất `YYYY-MM-DD` (`15/09/2026` → `2026-09-15`). | Loại nếu rỗng, sai mẫu hoặc ngày không tồn tại (`INVALID_PAID_DATE`). |
| `MySQL.so_tien` | `payments.amount_vnd` | `DECIMAL(15,0)` | Đọc số nguyên dương, bỏ số `0` dẫn đầu (`"0500000"` → `500000`). | Loại nếu không phải số nguyên dương `> 0` hoặc vượt 15 chữ số (`INVALID_AMOUNT`). |

---

## 3. Thứ tự kiểm tra ưu tiên và xử lý trùng

Mỗi bản ghi bị loại chỉ được ghi nhận **đúng 1 lần** theo bước đầu tiên phát hiện lỗi:

1. **Bước 1 — Trường bắt buộc, độ dài và kiểu dữ liệu:** Kiểm tra theo thứ tự cột của bảng. Nếu vi phạm → ghi `rejected.csv`, tính vào `invalid_count`.
2. **Bước 2 — Phát hiện trùng và xung đột theo khóa chuẩn hóa:**
   - Tập `students` nhóm theo `student_id`; tập `payments` nhóm theo `payment_id`.
   - Sắp xếp các bản ghi trong cùng nhóm theo `source_row` tăng dần.
   - Nếu tất cả các dòng trong nhóm có **cùng nội dung sau chuẩn hóa**: giữ dòng có `source_row` nhỏ nhất; các dòng dư còn lại ghi `rejected.csv` với mã `DUPLICATE_STUDENT_ID` hoặc `DUPLICATE_PAYMENT_ID` (tính vào `duplicate_count`).
   - Nếu có ít nhất hai dòng **khác nội dung sau chuẩn hóa**: loại **toàn bộ** các dòng trong nhóm khóa đó vào `rejected.csv` với mã `CONFLICTING_KEY` (tính vào `invalid_count`).
3. **Bước 3 — Toàn vẹn tham chiếu:** Thực hiện `students` trước để thu được tập `student_id` sạch. Với các giao dịch qua Bước 1–2, nếu `student_id` không nằm trong tập sinh viên sạch → loại vào `rejected.csv` với mã `UNKNOWN_STUDENT_ID` (tính vào `invalid_count`).

---

## 4. Danh mục mã lỗi (`reason` trong `rejected.csv`)

- **Lỗi dữ liệu sinh viên (`source = "students"`):** `MISSING_STUDENT_ID`, `STUDENT_ID_TOO_LONG`, `MISSING_FULL_NAME`, `FULL_NAME_TOO_LONG`, `INVALID_BIRTH_DATE`, `DUPLICATE_STUDENT_ID`, `CONFLICTING_KEY`.
- **Lỗi dữ liệu thanh toán (`source = "payments"`):** `MISSING_PAYMENT_ID`, `PAYMENT_ID_TOO_LONG`, `MISSING_STUDENT_ID`, `STUDENT_ID_TOO_LONG`, `INVALID_PAID_DATE`, `INVALID_AMOUNT`, `DUPLICATE_PAYMENT_ID`, `CONFLICTING_KEY`, `UNKNOWN_STUDENT_ID`.

---

## 5. Giao diện hàm `transform(...)` và thống kê trả về

```python
transform(raw_dir, clean_dir, rejected_path) -> dict[str, int]
```

Giá trị trả về dùng để `main.py` ghi trực tiếp vào `summary.json["transform"]`:

| Key | Ý nghĩa |
| --- | --- |
| `students_clean` | Số bản ghi sinh viên hợp lệ ghi vào `clean/students.csv`. |
| `payments_clean` | Số bản ghi giao dịch hợp lệ ghi vào `clean/payments.csv`. |
| `students_rejected` | Số dòng có `source = "students"` trong `rejected.csv`. |
| `payments_rejected` | Số dòng có `source = "payments"` trong `rejected.csv`. |
| `rejected_total` | Tổng số dòng trong `rejected.csv` (`students_rejected + payments_rejected`). |
| `duplicate_count` | Tổng số bản sao trùng hoàn toàn bị loại (`DUPLICATE_STUDENT_ID`, `DUPLICATE_PAYMENT_ID`). |
| `invalid_count` | Tổng số dòng lỗi trường/kiểu, xung đột khóa (`CONFLICTING_KEY`) và sai tham chiếu (`UNKNOWN_STUDENT_ID`). |

Ràng buộc đối soát: `rejected_total == students_rejected + payments_rejected == duplicate_count + invalid_count`.
