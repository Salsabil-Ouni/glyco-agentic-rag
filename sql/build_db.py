"""Create and fill sql/glyco.db from schema.sql and the CSV files in seed/.

Run:  python sql/build_db.py
"""
import csv
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLES = ["proteins", "glycans", "glycosylations"]   # parents first (foreign keys)


def main() -> None:
    db = HERE / "glyco.db"
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    for table in TABLES:
        with open(HERE / "seed" / f"{table}.csv", encoding="utf-8", newline="") as f:
            header, *rows = csv.reader(f)
        marks = ", ".join("?" * len(header))
        con.executemany(f"INSERT INTO {table} ({', '.join(header)}) VALUES ({marks})",
                        [[v if v != "" else None for v in r] for r in rows])
        print(f"{table:<15} {con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:>5} rows")
    con.commit()
    broken = con.execute("PRAGMA foreign_key_check").fetchall()
    print("foreign keys:", "OK" if not broken else f"{len(broken)} violations")
    con.close()


if __name__ == "__main__":
    main()
