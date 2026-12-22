"""Train a small classifier and inspect the training diagnostics."""
import avapy
from avapy import asql_checked as asql
import ava


if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    with ava.connect() as db:
        asql(".load 'data/customers.csv' AS customers parameter(format=flat, delimiter=',', header=true)")
        asql("RANDOM_FOREST churned FROM customers USING tenure, monthly_spend, tickets")
        with db.sql("SELECT * FROM customers_RF_STATS") as result:
            stats = dict(result.fetchall())
        with db.sql("SELECT * FROM customers_RF_IMPORTANCE") as result:
            importance = result.fetchall()
        with db.sql("SELECT * FROM customers_RF_CONFUSION") as result:
            confusion = result.fetchall()
        print(stats, importance, confusion, sep="\n")
        if stats["N_Classes"] != 2 or {r[0] for r in importance} != {"tenure", "monthly_spend", "tickets"}:
            raise ValueError("Unexpected classifier shape")
        if sum(row[2] for row in confusion) != 20:
            raise ValueError("The confusion matrix must account for all training rows")
