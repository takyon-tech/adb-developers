"""Use the last calibration in effect at the timestamp of each measurement."""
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
        asql(".load 'data/telemetry.csv' AS telemetry parameter(format=flat, delimiter=',', header=true)")
        asql(".load 'data/calibrations.csv' AS calibrations parameter(format=flat, delimiter=',', header=true)")
        with db.sql("""
            SELECT t.device_id, t.ts, t.reading, c.offset, t.reading - c.offset AS corrected
            FROM telemetry t ASOF JOIN calibrations c
            ON t.device_id = c.device_id AND t.ts = c.applied_at
            ORDER BY t.device_id, t.ts
        """) as result:
            rows = result.fetchall()
        with open("data/calibrations.csv", newline="", encoding="utf-8") as f:
            history = list(csv.DictReader(f))
        if len(rows) != 12:
            raise ValueError("Expected every telemetry row")
        for device, when, raw, offset, corrected in rows:
            eligible = [c for c in history if c["device_id"] == device and c["applied_at"] <= when]
            expected = float(max(eligible, key=lambda c: c["applied_at"])["offset"])
            if offset != expected or not math.isclose(corrected, raw - expected):
                raise ValueError("Unexpected calibration")
            print(device, when, round(corrected, 3))
