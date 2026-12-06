from datetime import datetime
import configparser
import json
from pathlib import Path

import mysql.connector

from etl.extract import extract
from etl.load import load
from etl.transform import transform


PROJECT_DIR = Path(__file__).resolve().parent
RUNS_DIR = PROJECT_DIR / "runs"
CONFIG_PATH = PROJECT_DIR / "config.ini"
STUDENTS_SOURCE_PATH = PROJECT_DIR / "data" / "students.csv"


def create_run_directory() -> tuple[str, Path]:
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = RUNS_DIR / run_id

    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    (run_dir / "clean").mkdir(parents=True, exist_ok=True)

    return run_id, run_dir


def connect_source() -> mysql.connector.MySQLConnection:
    config = configparser.ConfigParser()
    config.read(CONFIG_PATH, encoding="utf-8")
    mysql_config = config["mysql"]

    return mysql.connector.connect(
        host=mysql_config["host"],
        port=int(mysql_config["port"]),
        user=mysql_config["user"],
        password=mysql_config["password"],
        database=mysql_config["source_database"],
    )


def main() -> None:
    run_id, run_dir = create_run_directory()

    try:
        source_conn = connect_source()
        try:
            extract_stats = extract(
                students_csv_path=STUDENTS_SOURCE_PATH,
                source_conn=source_conn,
                raw_dir=run_dir / "raw",
            )
        finally:
            source_conn.close()

        transform_stats = transform(
            raw_dir=run_dir / "raw",
            clean_dir=run_dir / "clean",
            rejected_path=run_dir / "rejected.csv",
        )

        load_stats = load(
            clean_dir=run_dir / "clean",
            config_path=CONFIG_PATH,
            run_id=run_id,
        )

        summary = {
            "run_id": run_id,
            "status": "success",
            "input": extract_stats,
            "transform": transform_stats,
            "load": load_stats,
        }

    except Exception as error:
        summary = {
            "run_id": run_id,
            "status": "failed",
            "error": str(error),
        }
        raise

    finally:
        summary_path = run_dir / "summary.json"
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
