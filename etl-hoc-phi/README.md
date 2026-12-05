# ETL học phí

Chương trình ETL ghép dữ liệu sinh viên từ CSV với giao dịch học phí từ MySQL.

## Môi trường

- Windows
- Python 3.12
- MySQL Server 8.0
- MySQL Connector/Python 9.5.0

## Cài đặt

Chạy các lệnh sau trong thư mục `etl-hoc-phi`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item config.example.ini config.ini
```

Điền máy chủ, cổng, tài khoản và mật khẩu MySQL vào `config.ini`. Với bộ mẫu, cơ sở dữ liệu nguồn là `finance_source` và cơ sở dữ liệu đích là `etl_report`.

## Chuẩn bị dữ liệu và chạy demo

1. Mở MySQL Workbench và chạy `sql/01_source.sql` để nạp 30 giao dịch nguồn. Tệp `data/students.csv` cung cấp 30 hồ sơ sinh viên.
2. Chạy `sql/02_target.sql` để tạo hai bảng đích. Bắt đầu phép thử lần 1 với hai bảng đích trống.
3. Chạy `main.py`, sau đó chạy `sql/03_verify.sql` để đối soát dữ liệu đích.
4. Giữ nguyên dữ liệu nguồn và hai bảng đích. Chạy lại `main.py` và chạy lại `sql/03_verify.sql`.

```powershell
.\.venv\Scripts\python.exe main.py
```

Mỗi lần chạy tạo một thư mục `runs/<run_id>/`. Bước Extract lưu hai tệp `raw/`. Transform ghi hai tệp `clean/` và `rejected.csv`. `summary.json` ghi số đếm theo từng bước, trạng thái chạy và số bản ghi thêm mới, cập nhật, giữ nguyên của từng bảng đích.

| Chỉ tiêu kỳ vọng | Lần 1 | Lần 2 với cùng dữ liệu |
|---|---:|---:|
| Số dòng nguồn sinh viên / thanh toán | 30 / 30 | 30 / 30 |
| Số dòng sạch sinh viên / thanh toán | 26 / 25 | 26 / 25 |
| Số dòng bị loại | 9 | 9 |
| Bản ghi thêm / sửa / giữ nguyên | 51 / 0 / 0 | 0 / 0 / 51 |
| Giao dịch của SV001 | 2 | 2 |
| Tổng học phí của SV001 | 800.000 đồng | 800.000 đồng |

Xem [bảng kê 9 dòng sai hoặc trùng](docs/test-cases.md) và [quy tắc ánh xạ](docs/mapping.md).

[Kết quả hai lần chạy](docs/evidence.md) ghi số liệu thực tế và mã lần chạy.
