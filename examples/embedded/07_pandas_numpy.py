"""Convert a small aggregate to a pandas DataFrame and a NumPy array."""
import avapy
from avapy import asql_checked as asql
import ava
import numpy as np
import pandas as pd

if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    with ava.connect() as db:
        asql(".load 'data/sales.csv' AS sales parameter(format=flat, delimiter=',', header=true)")
        with db.sql("SELECT region, SUM(revenue) AS total_revenue FROM sales GROUP BY region ORDER BY region") as result:
            frame = pd.DataFrame.from_records(result.fetchall(), columns=["region", "total_revenue"])
        totals = frame["total_revenue"].to_numpy()
        np.testing.assert_array_equal(totals, [42500643, 19189832, 32120085])
        print(frame)
        print("All regions", totals.sum())
