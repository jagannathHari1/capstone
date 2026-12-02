import argparse
import sqlite3
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up this project's SQLite DB.")
    parser.add_argument(
        "destination",
        nargs="?",
        type=Path,
        default=Path("backups/netpulse-before-demo-alerts.sqlite"),
    )
    args = parser.parse_args()

    source_path = Path("netpulse.db")
    if not source_path.is_file():
        raise FileNotFoundError(f"Database not found: {source_path.resolve()}")
    if args.destination.exists():
        raise FileExistsError(
            f"Refusing to overwrite an existing backup: {args.destination.resolve()}"
        )

    args.destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source_path) as source:
        with sqlite3.connect(args.destination) as target:
            source.backup(target)
    print(f"Database backup created: {args.destination.resolve()}")


if __name__ == "__main__":
    main()
