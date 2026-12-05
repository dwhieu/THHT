"""Extract student and payment source records without cleaning their values."""

import csv
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


STUDENTS_HEADER = ("ma_sv", "ho_ten", "ngay_sinh")
PAYMENTS_HEADER = ("source_row", "ma_gd", "ma_sv", "ngay_thu", "so_tien")
PAYMENTS_QUERY = """
    SELECT source_row, ma_gd, ma_sv, ngay_thu, so_tien
    FROM payments_raw
    ORDER BY source_row
"""


def _read_students(path):
    with path.open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.reader(csv_file, strict=True)
        header = next(reader, None)
        if header != list(STUDENTS_HEADER):
            expected = ",".join(STUDENTS_HEADER)
            raise ValueError(f"{path.name}: expected CSV header {expected}")

        rows = []
        for row in reader:
            if not row:
                continue
            source_row = len(rows) + 1
            if len(row) != len(STUDENTS_HEADER):
                raise ValueError(
                    f"{path.name}: record {source_row} has {len(row)} columns; "
                    f"expected {len(STUDENTS_HEADER)}"
                )
            rows.append((source_row, *row))
    return rows


def _write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(header)
        writer.writerows(rows)


def extract(students_csv_path, source_conn, raw_dir):
    """Export two raw CSVs and return their counts.

    The caller owns source_conn, which must select the source database.
    """
    students = _read_students(Path(students_csv_path))
    with closing(source_conn.cursor()) as cursor:
        cursor.execute(PAYMENTS_QUERY)
        payments = cursor.fetchall()

    destination = Path(raw_dir)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="extract-", dir=destination.parent) as staging_dir:
        staging = Path(staging_dir)
        student_output = staging / "students.csv"
        payment_output = staging / "payments.csv"
        _write_csv(student_output, ("source_row", *STUDENTS_HEADER), students)
        _write_csv(payment_output, PAYMENTS_HEADER, payments)

        destination.mkdir(exist_ok=True)
        student_output.replace(destination / student_output.name)
        payment_output.replace(destination / payment_output.name)

    return {"students_raw": len(students), "payments_raw": len(payments)}
