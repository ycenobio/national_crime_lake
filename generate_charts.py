import os
from collections import defaultdict
import matplotlib.pyplot as plt

try:
    import mysql.connector as db_driver
except ImportError:
    try:
        import pymysql as db_driver
    except ImportError:
        import mariadb as db_driver

conn = db_driver.connect(
    host="localhost",
    user="crime_app",
    password=os.environ.get("CRIME_DB_PASS", "CrimeLake2026!"),
    database="national_crime_lake",
)
cur = conn.cursor()

# 1. 24-Hour Crime Activity Curve
cur.execute("SELECT city, hour_24h, incident_count FROM v_city_peak_hours ORDER BY hour_24h")
hourly = defaultdict(lambda: [0] * 24)
for city, hr, cnt in cur.fetchall():
    if hr is not None and 0 <= int(hr) <= 23:
        hourly[city][int(hr)] = int(cnt)

plt.figure(figsize=(11, 5))
for city in sorted(hourly.keys()):
    plt.plot(range(24), hourly[city], marker="o", linewidth=2, label=city)
plt.title("National Crime Lake: 24-Hour Incident Activity Curve Across 5 Jurisdictions", fontsize=13, fontweight="bold")
plt.xlabel("Hour of Day (0-23)")
plt.ylabel("Incident Count")
plt.xticks(range(24))
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig("/home/yovanny/projects/crime-lake/chart_24h_activity.png", dpi=150)
plt.close()

# 2. Standardized Disposition Breakdown
cur.execute("SELECT city, normalized_status, COUNT(*) FROM v_normalized_crime_incidents GROUP BY city, normalized_status")
rows = cur.fetchall()
cities = sorted({row[0] for row in rows})
statuses = ["ARREST_OR_CLEARED", "OPEN_INVESTIGATION", "REPORTED_COMPLETED", "ATTEMPTED"]
data_map = {(c, s): 0 for c in cities for s in statuses}
for city, st, cnt in rows:
    if st in statuses:
        data_map[(city, st)] = int(cnt)

plt.figure(figsize=(10, 5))
bottoms = [0] * len(cities)
colors = ["#2b8cbe", "#f03b20", "#31a354", "#feb24c"]
for st, color in zip(statuses, colors):
    vals = [data_map[(c, st)] for c in cities]
    plt.bar(cities, vals, bottom=bottoms, label=st, color=color)
    bottoms = [b + v for b, v in zip(bottoms, vals)]

plt.title("National Crime Lake: Standardized Case Disposition by City", fontsize=13, fontweight="bold")
plt.xlabel("Jurisdiction")
plt.ylabel("Total Records")
plt.grid(axis="y", linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig("/home/yovanny/projects/crime-lake/chart_city_dispositions.png", dpi=150)
plt.close()

cur.close()
conn.close()
print("[+] Saved chart_24h_activity.png and chart_city_dispositions.png")
