#!/usr/bin/env python3
import json
import urllib.request
import pymysql

def build_socrata_url(domain, dataset_id, limit=5000, offset=0):
    return f"https://{domain}/resource/{dataset_id}.json?$limit={limit}&$offset={offset}"

def run_nyc():
    conn = pymysql.connect(
        host="localhost",
        user="crime_app",
        password="CrimeLake2026!",
        database="national_crime_lake",
        charset="utf8mb4"
    )
    cursor = conn.cursor()
    sql = """
    INSERT IGNORE INTO incidents (
        city, state_code, source_incident_id, date_occ, time_occ,
        district_or_area, crime_code, crime_category, premise_desc,
        weapon_desc, status_desc, location_address, lat, lon
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    total_new = 0
    for offset in range(0, 25000, 5000):
        url = build_socrata_url("data.cityofnewyork.us", "5uac-w243", 5000, offset)
        print(f"[*] Fetching New York chunk offset={offset}...")
        req = urllib.request.Request(url, headers={"User-Agent": "CrimeLakeETL/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310
            records = json.loads(resp.read().decode("utf-8"))

        batch = []
        for r in records:
            inc_id = r.get("cmplnt_num")
            if not inc_id:
                continue
            raw_dt = r.get("cmplnt_fr_dt")
            date_occ = raw_dt[:10] if raw_dt else None
            raw_tm = r.get("cmplnt_fr_tm")
            time_occ = raw_tm[:8] if raw_tm and ":" in raw_tm else None
            cat = f"{r.get('ofns_desc', '')} - {r.get('pd_desc', '')}".strip(" -")
            lat = float(r["latitude"]) if r.get("latitude") else None
            lon = float(r["longitude"]) if r.get("longitude") else None

            batch.append((
                "New York", "NY", str(inc_id)[:64], date_occ, time_occ,
                str(r.get("boro_nm"))[:100] if r.get("boro_nm") else None,
                str(r.get("ky_cd"))[:32] if r.get("ky_cd") else None,
                cat[:255] if cat else None,
                str(r.get("prem_typ_desc"))[:255] if r.get("prem_typ_desc") else None,
                None,
                str(r.get("crm_atpt_cptd_cd"))[:100] if r.get("crm_atpt_cptd_cd") else None,
                None, lat, lon
            ))

        if batch:
            cursor.executemany(sql, batch)
            conn.commit()
            total_new += cursor.rowcount

    print(f"[+] New York complete: {total_new} newly inserted rows.")
    cursor.close()
    conn.close()

if __name__ == "__main__":
    run_nyc()
