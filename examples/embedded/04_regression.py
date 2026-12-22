"""Fit a linear model for monthly spend and inspect its coefficients."""
import avapy
from avapy import asql_checked as asql
import ava
import ctypes
import math
import os

if __name__ == "__main__":
    asql("/fw on")
    asql("/v off")
    asql("/pl 8")
    with ava.connect() as db:
        # Make already-loaded MKL symbols visible to dynamically selected CPU kernels.
        if hasattr(os, "RTLD_NOLOAD"):
            for lib in ("libmkl_intel_lp64.so.1", "libmkl_intel_thread.so.1", "libmkl_core.so.1"):
                try:
                    ctypes.CDLL(lib, mode=ctypes.RTLD_GLOBAL | os.RTLD_NOLOAD)
                except OSError:
                    pass  # A build with a different math runtime needs no MKL adjustment.
        asql(".load 'data/customers.csv' AS customers parameter(format=flat, delimiter=',', header=true)")
        asql("REGRESS monthly_spend FROM customers USING tenure, tickets")
        with db.sql("SELECT * FROM customers_REGRESS_COEF_DETAIL") as result:
            for row in result.fetchall():
                print(*row)
        with db.sql("SELECT * FROM customers_REGRESS_STATS") as result:
            stats = dict(result.fetchall())
        print(stats)
        if stats["Observations"] != 20 or not math.isclose(stats["R_squared"], 0.893996109, abs_tol=1e-6):
            raise ValueError("Unexpected fit on the tutorial dataset")
