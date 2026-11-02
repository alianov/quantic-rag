"""Apply the small idempotent application schema using the migration credential."""
from pathlib import Path
import psycopg

from quantic.config import ROOT, database_parameters


def main():
    with psycopg.connect(**database_parameters(migrator=True)) as connection:
        for path in sorted((ROOT / "migrations").glob("*.sql")):
            connection.execute(path.read_text())
    print("Application migrations applied.")


if __name__ == "__main__":
    main()
