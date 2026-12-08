"""Create a tiny, clearly labelled synthetic benchmark CSV for development only."""
import csv, random
from pathlib import Path

samples = [
    ("There is a deep pothole near the bus stop", "Roads & Public Works", "High"),
    ("A streetlight is not working in our lane", "Electricity", "Medium"),
    ("The drainage is overflowing onto the road", "Drainage & Sanitation", "High"),
    ("There is an exposed electric wire near a school", "Electricity", "Critical"),
    ("Drinking water may be contaminated", "Water Supply", "Critical"),
    ("Garbage has not been collected for two days", "Drainage & Sanitation", "Medium"),
    ("Please provide information about a property certificate", "Municipal Administration", "Low"),
    ("A large road section has collapsed", "Roads & Public Works", "Critical"),
    ("Water pipeline leakage near the market", "Water Supply", "High"),
    ("Mosquito breeding is reported near houses", "Public Health", "High"),
]
out = Path(__file__).with_name("synthetic_grievances.csv")
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["text","department","risk"])
    for row in samples: w.writerow(row)
print(f"Created {out}")
print("Synthetic development data only; not evidence of real-world model performance.")
