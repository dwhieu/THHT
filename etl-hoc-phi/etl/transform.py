"""Transform module for cleaning, deduplicating, and validating student & payment CSVs."""

import csv
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

MAX_ID_LEN = 20
MAX_NAME_LEN = 150
MAX_AMOUNT_VND = Decimal("999999999999999")
DATE_FORMATS = ("%d/%m/%Y", "%Y-%m-%d")

CLEAN_STUDENTS_HEADER = ("student_id", "full_name", "birth_date")
CLEAN_PAYMENTS_HEADER = ("payment_id", "student_id", "paid_date", "amount_vnd")
REJECTED_HEADER = ("source", "source_row", "record_key", "reason")


def _normalize_id(value: Optional[str]) -> str:
    """Trim surrounding whitespace and uppercase an identifier."""
    return (value or "").strip().upper()


def _normalize_name(value: Optional[str]) -> str:
    """Collapse redundant whitespace while preserving Vietnamese characters."""
    return " ".join((value or "").split())


def _parse_date(value: Optional[str]) -> Optional[str]:
    """Parse DD/MM/YYYY or YYYY-MM-DD strictly and return YYYY-MM-DD, or None if invalid."""
    raw = (value or "").strip()
    if not raw:
        return None
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(raw, fmt)
            if 1000 <= dt.year <= 9999:
                return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _parse_amount(value: Optional[str]) -> Optional[str]:
    """Parse a positive integer VND amount within DECIMAL(15,0) bounds, or None if invalid."""
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        return None
    if not amount.is_finite() or amount != amount.to_integral_value():
        return None
    if amount <= 0 or amount > MAX_AMOUNT_VND:
        return None
    return str(int(amount))


def _row_sort_key(source_row: str) -> Tuple[int, int, str]:
    """Sort numeric source_row values numerically before non-numeric fallbacks."""
    s = (source_row or "").strip()
    if s.isdigit():
        return (0, int(s), s)
    return (1, 0, s)


def _read_csv(path: Path) -> List[Dict[str, str]]:
    """Read a UTF-8 (with optional BOM) CSV file into a list of row dicts."""
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _write_csv(path: Path, header: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    """Write rows to a UTF-8 CSV file with header, creating parent directories if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _deduplicate_by_key(
    rows: List[Dict[str, str]],
    source_name: str,
    key_field: str,
    payload_fields: Sequence[str],
    duplicate_reason: str,
    rejected_rows: List[Tuple[str, str, str, str]],
) -> Tuple[List[Dict[str, str]], int, int]:
    """Group validated rows by key: keep smallest source_row on exact match, reject all on conflict."""
    groups: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[row[key_field]].append(row)

    accepted: List[Dict[str, str]] = []
    duplicate_count = 0
    conflict_count = 0

    for key, group in groups.items():
        group.sort(key=lambda r: _row_sort_key(r["source_row"]))
        payloads = {tuple(r[field] for field in payload_fields) for r in group}
        if len(payloads) == 1:
            accepted.append(group[0])
            for dup in group[1:]:
                rejected_rows.append((source_name, dup["source_row"], key, duplicate_reason))
                duplicate_count += 1
        else:
            for item in group:
                rejected_rows.append((source_name, item["source_row"], key, "CONFLICTING_KEY"))
                conflict_count += 1

    accepted.sort(key=lambda r: _row_sort_key(r["source_row"]))
    return accepted, duplicate_count, conflict_count


def _validate_students(
    raw_students: List[Dict[str, str]],
    rejected_rows: List[Tuple[str, str, str, str]],
) -> Tuple[List[Dict[str, str]], int]:
    """Validate required fields, lengths, and birth_date for raw student rows."""
    valid: List[Dict[str, str]] = []
    invalid_count = 0

    for row in raw_students:
        source_row = (row.get("source_row") or "").strip()
        student_id = _normalize_id(row.get("ma_sv"))
        full_name = _normalize_name(row.get("ho_ten"))
        birth_date = _parse_date(row.get("ngay_sinh"))

        if not student_id:
            rejected_rows.append(("students", source_row, "", "MISSING_STUDENT_ID"))
            invalid_count += 1
            continue
        if len(student_id) > MAX_ID_LEN:
            rejected_rows.append(("students", source_row, student_id, "STUDENT_ID_TOO_LONG"))
            invalid_count += 1
            continue
        if not full_name:
            rejected_rows.append(("students", source_row, student_id, "MISSING_FULL_NAME"))
            invalid_count += 1
            continue
        if len(full_name) > MAX_NAME_LEN:
            rejected_rows.append(("students", source_row, student_id, "FULL_NAME_TOO_LONG"))
            invalid_count += 1
            continue
        if birth_date is None:
            rejected_rows.append(("students", source_row, student_id, "INVALID_BIRTH_DATE"))
            invalid_count += 1
            continue

        valid.append(
            {
                "source_row": source_row,
                "student_id": student_id,
                "full_name": full_name,
                "birth_date": birth_date,
            }
        )

    return valid, invalid_count


def _validate_payments(
    raw_payments: List[Dict[str, str]],
    rejected_rows: List[Tuple[str, str, str, str]],
) -> Tuple[List[Dict[str, str]], int]:
    """Validate required fields, lengths, paid_date, and amount_vnd for raw payment rows."""
    valid: List[Dict[str, str]] = []
    invalid_count = 0

    for row in raw_payments:
        source_row = (row.get("source_row") or "").strip()
        payment_id = _normalize_id(row.get("ma_gd"))
        student_id = _normalize_id(row.get("ma_sv"))
        paid_date = _parse_date(row.get("ngay_thu"))
        amount_vnd = _parse_amount(row.get("so_tien"))

        if not payment_id:
            rejected_rows.append(("payments", source_row, "", "MISSING_PAYMENT_ID"))
            invalid_count += 1
            continue
        if len(payment_id) > MAX_ID_LEN:
            rejected_rows.append(("payments", source_row, payment_id, "PAYMENT_ID_TOO_LONG"))
            invalid_count += 1
            continue
        if not student_id:
            rejected_rows.append(("payments", source_row, payment_id, "MISSING_STUDENT_ID"))
            invalid_count += 1
            continue
        if len(student_id) > MAX_ID_LEN:
            rejected_rows.append(("payments", source_row, payment_id, "STUDENT_ID_TOO_LONG"))
            invalid_count += 1
            continue
        if paid_date is None:
            rejected_rows.append(("payments", source_row, payment_id, "INVALID_PAID_DATE"))
            invalid_count += 1
            continue
        if amount_vnd is None:
            rejected_rows.append(("payments", source_row, payment_id, "INVALID_AMOUNT"))
            invalid_count += 1
            continue

        valid.append(
            {
                "source_row": source_row,
                "payment_id": payment_id,
                "student_id": student_id,
                "paid_date": paid_date,
                "amount_vnd": amount_vnd,
            }
        )

    return valid, invalid_count


def transform(
    raw_dir: Union[str, Path],
    clean_dir: Union[str, Path],
    rejected_path: Union[str, Path],
) -> Dict[str, int]:
    """Clean, deduplicate, and validate raw students & payments CSVs into clean_dir and rejected_path."""
    raw_path = Path(raw_dir)
    clean_path = Path(clean_dir)
    rej_path = Path(rejected_path)

    raw_students = _read_csv(raw_path / "students.csv")
    raw_payments = _read_csv(raw_path / "payments.csv")

    rejected_rows: List[Tuple[str, str, str, str]] = []

    # Step 1 & 2 for students: field validation -> deduplication/conflict detection.
    valid_students, student_field_invalid = _validate_students(raw_students, rejected_rows)
    clean_students, student_dups, student_conflicts = _deduplicate_by_key(
        rows=valid_students,
        source_name="students",
        key_field="student_id",
        payload_fields=("full_name", "birth_date"),
        duplicate_reason="DUPLICATE_STUDENT_ID",
        rejected_rows=rejected_rows,
    )
    valid_student_ids = {row["student_id"] for row in clean_students}

    # Step 1 & 2 for payments: field validation -> deduplication/conflict detection.
    valid_payments, payment_field_invalid = _validate_payments(raw_payments, rejected_rows)
    deduped_payments, payment_dups, payment_conflicts = _deduplicate_by_key(
        rows=valid_payments,
        source_name="payments",
        key_field="payment_id",
        payload_fields=("student_id", "paid_date", "amount_vnd"),
        duplicate_reason="DUPLICATE_PAYMENT_ID",
        rejected_rows=rejected_rows,
    )

    # Step 3 for payments: referential integrity against accepted clean students.
    clean_payments: List[Dict[str, str]] = []
    ref_invalid = 0
    for row in deduped_payments:
        if row["student_id"] not in valid_student_ids:
            rejected_rows.append(
                ("payments", row["source_row"], row["payment_id"], "UNKNOWN_STUDENT_ID")
            )
            ref_invalid += 1
        else:
            clean_payments.append(row)

    rejected_rows.sort(key=lambda item: (0 if item[0] == "students" else 1, _row_sort_key(item[1])))

    _write_csv(
        clean_path / "students.csv",
        CLEAN_STUDENTS_HEADER,
        [(r["student_id"], r["full_name"], r["birth_date"]) for r in clean_students],
    )
    _write_csv(
        clean_path / "payments.csv",
        CLEAN_PAYMENTS_HEADER,
        [
            (r["payment_id"], r["student_id"], r["paid_date"], r["amount_vnd"])
            for r in clean_payments
        ],
    )
    _write_csv(rej_path, REJECTED_HEADER, rejected_rows)

    students_rejected = sum(1 for item in rejected_rows if item[0] == "students")
    payments_rejected = sum(1 for item in rejected_rows if item[0] == "payments")
    duplicate_count = student_dups + payment_dups
    invalid_count = (
        student_field_invalid
        + student_conflicts
        + payment_field_invalid
        + payment_conflicts
        + ref_invalid
    )

    return {
        "students_clean": len(clean_students),
        "payments_clean": len(clean_payments),
        "students_rejected": students_rejected,
        "payments_rejected": payments_rejected,
        "rejected_total": students_rejected + payments_rejected,
        "duplicate_count": duplicate_count,
        "invalid_count": invalid_count,
    }
