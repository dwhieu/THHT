"""Self-contained verification tests for etl.transform.transform()."""

import csv
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from etl.transform import transform


def _write_raw_csv(path: Path, header, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _read_csv_rows(path: Path):
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        raw_dir = root / "raw"
        clean_dir = root / "clean"
        rejected_path = root / "rejected.csv"

        _write_raw_csv(
            raw_dir / "students.csv",
            ["source_row", "ma_sv", "ho_ten", "ngay_sinh"],
            [
                ["1", " sv001 ", "  Lê   Minh  An ", "17/04/2006"],
                ["2", "SV002", "Trần Thị Bình", "2005-08-22"],
                ["3", "SV001", "Lê Minh An", "2006-04-17"],  # exact duplicate of row 1
                ["4", "   ", "Nguyễn Văn C", "01/01/2005"],  # missing ma_sv
                ["5", "SV003", "Phạm Thu Dung", "31/02/2026"],  # invalid date
                ["6", "SV004" * 5, "Quá dài ID", "01/01/2005"],  # id > 20 chars
                ["7", "SV005", "A" * 151, "01/01/2005"],  # name > 150 chars
            ],
        )

        _write_raw_csv(
            raw_dir / "payments.csv",
            ["source_row", "ma_gd", "ma_sv", "ngay_thu", "so_tien"],
            [
                ["1", " gd001 ", " sv001 ", "15/09/2026", "500000"],
                ["2", "GD002", "SV001", "2026-09-20", "300000"],
                ["3", "GD001", "SV001", "15/09/2026", "0500000"],  # exact duplicate of row 1
                ["4", "GD003", "SV002", "31/02/2026", "400000"],  # invalid date
                ["5", "GD004", "SV002", "16/09/2026", "-500000"],  # negative amount
                ["6", "GD005", "SV999", "16/09/2026", "400000"],  # unknown student
                ["7", "GD006", "SV003", "16/09/2026", "400000"],  # references rejected SV003
                ["8", "GD007", "SV002", "16/09/2026", "500000"],  # conflict with row 9
                ["9", "GD007", "SV002", "16/09/2026", "600000"],  # conflict with row 8
            ],
        )

        stats = transform(raw_dir, clean_dir, rejected_path)

        # Verify stats invariants
        assert stats == {
            "students_clean": 2,
            "payments_clean": 2,
            "students_rejected": 5,
            "payments_rejected": 7,
            "rejected_total": 12,
            "duplicate_count": 2,
            "invalid_count": 10,
        }, f"Unexpected stats: {stats}"
        assert stats["rejected_total"] == stats["students_rejected"] + stats["payments_rejected"]
        assert stats["rejected_total"] == stats["duplicate_count"] + stats["invalid_count"]

        # Verify clean/students.csv
        students_rows = _read_csv_rows(clean_dir / "students.csv")
        assert students_rows == [
            ["student_id", "full_name", "birth_date"],
            ["SV001", "Lê Minh An", "2006-04-17"],
            ["SV002", "Trần Thị Bình", "2005-08-22"],
        ], f"Unexpected students_rows: {students_rows}"

        # Verify clean/payments.csv & SV001 sum == 800000
        payments_rows = _read_csv_rows(clean_dir / "payments.csv")
        assert payments_rows == [
            ["payment_id", "student_id", "paid_date", "amount_vnd"],
            ["GD001", "SV001", "2026-09-15", "500000"],
            ["GD002", "SV001", "2026-09-20", "300000"],
        ], f"Unexpected payments_rows: {payments_rows}"
        sv001_total = sum(int(r[3]) for r in payments_rows[1:] if r[1] == "SV001")
        assert sv001_total == 800000

        # Verify rejected.csv
        rejected_rows = _read_csv_rows(rejected_path)
        assert rejected_rows == [
            ["source", "source_row", "record_key", "reason"],
            ["students", "3", "SV001", "DUPLICATE_STUDENT_ID"],
            ["students", "4", "", "MISSING_STUDENT_ID"],
            ["students", "5", "SV003", "INVALID_BIRTH_DATE"],
            ["students", "6", "SV004" * 5, "STUDENT_ID_TOO_LONG"],
            ["students", "7", "SV005", "FULL_NAME_TOO_LONG"],
            ["payments", "3", "GD001", "DUPLICATE_PAYMENT_ID"],
            ["payments", "4", "GD003", "INVALID_PAID_DATE"],
            ["payments", "5", "GD004", "INVALID_AMOUNT"],
            ["payments", "6", "GD005", "UNKNOWN_STUDENT_ID"],
            ["payments", "7", "GD006", "UNKNOWN_STUDENT_ID"],
            ["payments", "8", "GD007", "CONFLICTING_KEY"],
            ["payments", "9", "GD007", "CONFLICTING_KEY"],
        ], f"Unexpected rejected_rows: {rejected_rows}"

    print("All transform tests passed successfully!")


if __name__ == "__main__":
    run_tests()
