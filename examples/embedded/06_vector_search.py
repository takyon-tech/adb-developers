"""Rank device help articles using three explicit features and cosine similarity."""
import avapy
from avapy import asql_checked as asql
import ava
import csv
import math

if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    with ava.connect() as db:
        # Coordinates represent calibration, battery and connectivity. No model download.
        with open("data/docs.csv", newline="", encoding="utf-8") as f:
            articles = {int(r["doc_id"]): r["title"] for r in csv.DictReader(f)}
        asql("CREATE TABLE docs (id INT, embedding VECTOR(3))")
        asql("INSERT INTO docs VALUES (5, VECTOR(1.0, 0.0, 0.0))")
        asql("INSERT INTO docs VALUES (6, VECTOR(0.8, 0.0, 0.6))")
        asql("INSERT INTO docs VALUES (3, VECTOR(0.0, 1.0, 0.0))")
        with db.sql("""
            SELECT id, COSINE_SIMILARITY(embedding, VECTOR(1.0, 0.0, 0.0)) AS score
            FROM docs
        """) as result:
            hits = sorted(result.fetchall(), key=lambda r: r[1], reverse=True)
        if [k for k, score in hits] != [5, 6, 3] or not math.isclose(hits[1][1], 0.8, abs_tol=1e-6):
            raise ValueError("Unexpected ranking")
        for key, score in hits:
            print(round(score, 3), articles[key])
