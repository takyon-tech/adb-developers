"""Copy a query result into a temporary SQLite table for local reporting."""
import argparse
import sqlite3
from contextlib import closing

from workspace import connect, pages


def report(rows):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE sales(month TEXT PRIMARY KEY, revenue REAL NOT NULL)")
        db.executemany("INSERT INTO sales VALUES (?, ?)", rows)
        return db.execute("SELECT COUNT(*), SUM(revenue) FROM sales").fetchone()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Read sales from Observatory")
    if parser.parse_args().live:
        with connect() as client:
            print(report(pages(client)))
    else:
        result = report([("2026-01", 5120800), ("2026-02", 4988420)])
        if result != (2, 10109220):
            raise ValueError("Unexpected SQLite summary")
        print(result)
