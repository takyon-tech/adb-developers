"""Compute a three-month moving average and growth within each region."""
import avapy
from avapy import asql_checked as asql
import ava
import math

if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    with ava.connect() as db:
        asql(".load 'data/sales.csv' AS sales parameter(format=flat, delimiter=',', header=true)")
        with db.sql("""
            SELECT region, month, revenue, MAVG(revenue, 3) AS moving_avg,
                   LAG(revenue, 1) AS previous,
                   revenue / LAG(revenue, 1) - 1 AS growth
            FROM sales GROUP BY region ORDER BY region, month
        """) as result:
            rows = result.fetchall()
        history = {}
        for region, month, value, avg, previous, growth in rows:
            prior = history.setdefault(region, [])
            if previous != (prior[-1] if prior else None):
                raise ValueError("Lag must restart in each region")
            prior.append(value)
            window = prior[-3:]
            if not math.isclose(avg, sum(window) / len(window)):
                raise ValueError("Moving average mismatch")
            print(region, month, value, round(avg, 2), previous, growth)
        if len(rows) != 24 or len(history) != 3:
            raise ValueError("Expected 24 months across three regions")
