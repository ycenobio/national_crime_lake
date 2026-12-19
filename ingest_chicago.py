#!/usr/bin/env python3
import json
import urllib.request
from datetime import datetime
import mysql.connector

API_URL = "https://cityofchicago.org"

def fetch_chicago_data():
    print(f"[*] Fetching Chicago crime records from Socrata API...")
    req = urllib.request.Request(API_URL, headers={"User-Agent": "CrimeLakeETL/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310
        return json.loads(resp.read().decode("utf-8"))

def parse_datetime(dt_str):
    if not dt_str:
        return None, None
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", ""))
        return dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M:%S")
    except ValueError:
        return None, None

def load_into_mariadb(records):
    conn = mysql.connector.connect(
        host="localhost",
        user="crime_app",
        password="CrimeLake2026!",
        database="national_crime_lake"
    )
    cursor = conn.cursor()

    sql = """
    INSERT IGNORE INTO incidents (
        city, state_code, source_incident_id, date_occ, time_occ,
        district_or_area, crime_code, crime_category, premise_desc,
        weapon_desc, status_desc, location_address, lat, lon
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    rows = []
    for r in records:
        inc_id = r.get("id")
        if not inc_id:
            continue
        date_occ, time_occ = parse_datetime(r.get("date"))
        district = f"District {r['district']}" if r.get("district") else None
        primary = r.get("primary_type", "")
        desc = r.get("description", "")
        category = f"{primary} - {desc}".strip(" -") if (primary or desc) else None
        arrest_status = "Arrest Made" if r.get("arrest") is True else "No Arrest"

        rows.append((
            "Chicago",
            "IL",
            str(inc_id),
            date_occ,
            time_occ,
            district,
            r.get("iucr"),
            category,
            r.get("location_description"),
            None,
            arrest_status,
            r.get("block"),
            r.get("latitude"),
            r.get("longitude")
        ))

    cursor.executemany(sql, rows)
    conn.commit()
    inserted = cursor.rowcount
    cursor.close()
    conn.close()
    print(f"[+] Processed {len(rows)} records ({inserted} new rows inserted).")

if __name__ == "__main__":
    data = fetch_chicago_data()
    load_into_mariadb(data)
