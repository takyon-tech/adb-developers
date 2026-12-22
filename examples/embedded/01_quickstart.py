"""Aggregate eight months of synthetic sales by region."""
import avapy
from avapy import asql_checked as asql
import ava


if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    with ava.connect() as db:
        asql(".load 'data/sales.csv' AS sales parameter(format=flat, delimiter=',', header=true)")
        with db.sql("""
            SELECT region, COUNT(*) AS months, SUM(revenue) AS total_revenue,
                   AVG(revenue) AS avg_revenue
            FROM sales GROUP BY region ORDER BY region
        """) as result:
            rows = result.fetchall()
        for row in rows:
            print(*row)
        if [(r, total) for r, n, total, avg in rows] != [("AMER", 42500643), ("APAC", 19189832), ("EMEA", 32120085)]:
            raise ValueError("Unexpected regional totals")
        if any(n != 8 or avg != total / n for r, n, total, avg in rows):
            raise ValueError("Check the number of months and average")
