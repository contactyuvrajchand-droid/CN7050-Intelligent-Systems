"""Regenerate the included hypothetical AutoGuard dataset."""
from pathlib import Path
import csv
import numpy as np

OUT = Path(__file__).resolve().parent / "data" / "autoguard_synthetic_dataset.csv"
FEATURES = ["engine_temperature", "oil_pressure", "rpm", "vibration", "coolant_temperature", "battery_voltage"]
CLASSES = ["Normal", "Overheating", "Low oil pressure", "Engine misfire", "Cooling system fault"]
rng = np.random.default_rng(20261127)
rows = []
for fault in CLASSES:
    for _ in range(2000):
        t, oil, rpm = rng.normal(91,6), rng.normal(42,7), rng.normal(1850,500)
        vib, cool, batt = abs(rng.normal(1.15,.42)), rng.normal(87,6), rng.normal(13.8,.38)
        if fault == "Overheating": t, cool = rng.normal(116,8), rng.normal(109,8)
        elif fault == "Low oil pressure": oil, t = rng.normal(15,4.5), rng.normal(96,7)
        elif fault == "Engine misfire": vib, rpm = abs(rng.normal(3.9,.9)), rng.normal(1375,430)
        elif fault == "Cooling system fault": cool, t = rng.normal(110,8), rng.normal(105,9)
        values = [np.clip(t,55,145),np.clip(oil,2,90),np.clip(rpm,450,6500),np.clip(vib,.05,9),np.clip(cool,50,140),np.clip(batt,11,15.5)]
        rows.append([round(float(x),2) for x in values] + [fault])
rng.shuffle(rows)
OUT.parent.mkdir(exist_ok=True)
with OUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f); writer.writerow(FEATURES + ["fault_label"]); writer.writerows(rows)
print(f"Wrote {len(rows)} rows to {OUT}")
