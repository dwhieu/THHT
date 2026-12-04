from __future__ import annotations

import csv
import configparser
from decimal import Decimal
from pathlib import Path
from typing import Any

import mysql.connector


STUDENT_COLUMNS = ["student_id", "full_name", "birth_date"]
PAYMENT_COLUMNS = ["payment_id", "student_id", "paid_date", "amount_vnd"]


def read_csv(path: Path, expected_columns: list[str]) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != expected_columns:
            raise ValueError(
                f"Sai cột trong {path.name}: "
                f"{reader.fieldnames}; cần {expected_columns}"
            )

        return list(reader)


def empty_stats() -> dict[str, int]:
    return {
        "inserted": 0,
        "updated": 0,
        "unchanged": 0,
    }


def load_students(conn: Any, csv_path: Path) -> dict[str, int]:
    stats = empty_stats()
    rows = read_csv(csv_path, STUDENT_COLUMNS)
    cursor = conn.cursor()

    try:
        for row in rows:
            student_id = row["student_id"].strip().upper()
            full_name = row["full_name"].strip()
            birth_date = row["birth_date"].strip()

            cursor.execute(
                """
                SELECT full_name, birth_date
                FROM students
                WHERE student_id = %s
                """,
                (student_id,),
            )
            existing = cursor.fetchone()

            if existing is None:
                cursor.execute(
                    """
                    INSERT INTO students
                        (student_id, full_name, birth_date)
                    VALUES (%s, %s, %s)
                    """,
                    (student_id, full_name, birth_date),
                )
                stats["inserted"] += 1

            else:
                old_name, old_birth_date = existing
                old_birth_date_text = str(old_birth_date)

                if (
                    old_name == full_name
                    and old_birth_date_text == birth_date
                ):
                    stats["unchanged"] += 1
                else:
                    cursor.execute(
                        """
                        UPDATE students
                        SET full_name = %s,
                            birth_date = %s
                        WHERE student_id = %s
                        """,
                        (full_name, birth_date, student_id),
                    )
                    stats["updated"] += 1

    finally:
        cursor.close()

    return stats


def load_payments(conn: Any, csv_path: Path) -> dict[str, int]:
    stats = empty_stats()
    rows = read_csv(csv_path, PAYMENT_COLUMNS)
    cursor = conn.cursor()

    try:
        for row in rows:
            payment_id = row["payment_id"].strip().upper()
            student_id = row["student_id"].strip().upper()
            paid_date = row["paid_date"].strip()
            amount_vnd = Decimal(row["amount_vnd"].strip())

            cursor.execute(
                """
                SELECT student_id, paid_date, amount_vnd
                FROM payments
                WHERE payment_id = %s
                """,
                (payment_id,),
            )
            existing = cursor.fetchone()

            if existing is None:
                cursor.execute(
                    """
                    INSERT INTO payments
                        (payment_id, student_id, paid_date, amount_vnd)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        payment_id,
                        student_id,
                        paid_date,
                        amount_vnd,
                    ),
                )
                stats["inserted"] += 1

            else:
                (
                    old_student_id,
                    old_paid_date,
                    old_amount_vnd,
                ) = existing

                if (
                    old_student_id == student_id
                    and str(old_paid_date) == paid_date
                    and Decimal(str(old_amount_vnd)) == amount_vnd
                ):
                    stats["unchanged"] += 1
                else:
                    cursor.execute(
                        """
                        UPDATE payments
                        SET student_id = %s,
                            paid_date = %s,
                            amount_vnd = %s
                        WHERE payment_id = %s
                        """,
                        (
                            student_id,
                            paid_date,
                            amount_vnd,
                            payment_id,
                        ),
                    )
                    stats["updated"] += 1

    finally:
        cursor.close()

    return stats


def load(
    clean_dir: Path,
    config_path: Path,
    run_id: str,
) -> dict[str, Any]:
    config = configparser.ConfigParser()
    config.read(config_path, encoding="utf-8")
    mysql_config = config["mysql"]

    conn = mysql.connector.connect(
        host=mysql_config["host"],
        port=int(mysql_config["port"]),
        user=mysql_config["user"],
        password=mysql_config["password"],
        database=mysql_config["target_database"],
    )

    try:
        students_stats = load_students(
            conn,
            clean_dir / "students.csv",
        )

        payments_stats = load_payments(
            conn,
            clean_dir / "payments.csv",
        )

        conn.commit()

        return {
            "run_id": run_id,
            "students": students_stats,
            "payments": payments_stats,
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent.parent

    result = load(
        clean_dir=project_dir / "data" / "sample" / "clean",
        config_path=project_dir / "config.ini",
        run_id="sample",
    )

    print(result)