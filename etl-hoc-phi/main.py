from configparser import ConfigParser
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path

import mysql.connector

from etl.extract import extract
from etl.load import load
from etl.transform import transform


PROJECT_DIR = Path(__file__).resolve().parent
RUNS_DIR = PROJECT_DIR / "runs"
STUDENTS_CSV = PROJECT_DIR / "data" / "students.csv"
CONFIG_PATH = PROJECT_DIR / "config.ini"


def create_run_directory() -> tuple[str, Path]:
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True)
    (run_dir / "raw").mkdir()
    (run_dir / "clean").mkdir()
    return run_id, run_dir


def connect_source(config_path: Path):
    config = ConfigParser()
    if not config.read(config_path, encoding="utf-8"):
        raise FileNotFoundError(f"Thiếu tệp cấu hình {config_path.name}.")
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
    raw_dir = run_dir / "raw"
    clean_dir = run_dir / "clean"
    summary = {"run_id": run_id}

    try:
        with closing(connect_source(CONFIG_PATH)) as source_conn:
            summary["extract"] = extract(STUDENTS_CSV, source_conn, raw_dir)

        summary["transform"] = transform(raw_dir, clean_dir, run_dir / "rejected.csv")
        summary["load"] = load(
            clean_dir=clean_dir,
            config_path=CONFIG_PATH,
            run_id=run_id,
        )
        summary["status"] = "success"
    except Exception as error:
        summary["status"] = "failed"
        summary["error"] = str(error)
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
