from datetime import datetime
import json
from pathlib import Path
import shutil

from etl.load import load


PROJECT_DIR = Path(__file__).resolve().parent
RUNS_DIR = PROJECT_DIR / "runs"
SAMPLE_DIR = PROJECT_DIR / "data" / "sample"


def create_run_directory() -> tuple[str, Path]:
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = RUNS_DIR / run_id

    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    (run_dir / "clean").mkdir(parents=True, exist_ok=True)

    return run_id, run_dir


def copy_sample_files(run_dir: Path) -> None:
    shutil.copy2(
        SAMPLE_DIR / "clean" / "students.csv",
        run_dir / "clean" / "students.csv",
    )

    shutil.copy2(
        SAMPLE_DIR / "clean" / "payments.csv",
        run_dir / "clean" / "payments.csv",
    )

    shutil.copy2(
        SAMPLE_DIR / "rejected.csv",
        run_dir / "rejected.csv",
    )


def main() -> None:
    run_id, run_dir = create_run_directory()
    copy_sample_files(run_dir)

    try:
        load_stats = load(
            clean_dir=run_dir / "clean",
            config_path=PROJECT_DIR / "config.ini",
            run_id=run_id,
        )

        summary = {
            "run_id": run_id,
            "status": "success",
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