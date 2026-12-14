#!/usr/bin/env python3
import json
import urllib.request
from datetime import datetime
import pymysql

def build_socrata_url(domain, dataset_id, order_col, limit=25000):
    return f"https://{domain}/resource/{dataset_id}.json?$limit={limit}&$order={order_col}%20DESC"

CITIES = [
    {
        "city": "Chicago",
        "state": "IL",
        "url": build_socrata_url("data.cityofchicago.org", "ijzp-q8t2", "date"),
        "map": lambda r: (
            r.get("id"),
            r.get("date"),
            None,
            f"District {r['district']}" if r.get("district") else None,
            r.get("iucr"),
            f"{r.get('primary_type', '')} - {r.get('description', '')}".strip(" -"),
            r.get("location_description"),
            None,
            "Arrest Made" if r.get("arrest") is True else "No Arrest",
            r.get("block"),
            r.get("latitude"),
            r.get("longitude"),
        ),
    },
    {
        "city": "New York",
        "state": "NY",
        "url": build_socrata_url("data.cityofnewyork.us", "5uac-w243", "cmplnt_fr_dt"),
        "map": lambda r: (
            r.get("cmplnt_num"),
            r.get("cmplnt_fr_dt"),
            r.get("cmplnt_fr_tm"),
            r.get("boro_nm"),
            r.get("ky_cd"),
            f"{r.get('ofns_desc', '')} - {r.get('pd_desc', '')}".strip(" -"),
            r.get("prem_typ_desc"),
            None,
            r.get("crm_atpt_cptd_cd"),
            None,
            r.get("latitude"),
            r.get("longitude"),
        ),
    },
    {
        "city": "Seattle",
        "state": "WA",
        "url": build_socrata_url("data.seattle.gov", "tazs-3rd5", "offense_date"),
        "map": lambda r: (
            r.get("offense_id") or r.get("report_number"),
            r.get("offense_date"),
            None,
            r.get("precinct"),
            r.get("nibrs_group_a_b"),
            r.get("nibrs_crime_against_category"),
            None,
            None,
            None,
            r.get("_100_block_address"),
            r.get("latitude"),
            r.get("longitude"),
        ),
    },
    {
        "city": "Austin",
        "state": "TX",
        "url": build_socrata_url("data.austintexas.gov", "fdj4-gpfu", "occ_date"),
        "map": lambda r: (
            r.get("incident_report_number"),
            r.get("occ_date"),
            r.get("occ_time"),
            r.get("apd_district") or r.get("council_district"),
            r.get("ucr_code"),
            r.get("crime_type"),
            r.get("location_type"),
            None,
            r.get("clearance_status"),
            r.get("address"),
            r.get("latitude"),
            r.get("longitude"),
        ),
    },
]

def normalize_dt(date_str, time_str=None):
    date_occ, time_occ = None, None
    if date_str:
        try:
            dt = datetime.fromisoformat(str(date_str).replace("Z", ""))
            date_occ = dt.strftime("%Y-%m-%d")
            if not time_str and ("T" in str(date_str) or " " in str(date_str)):
                time_occ = dt.strftime("%H:%M:%S")
        except ValueError:
            pass
    if time_str:
        s = str(time_str).strip()
        if ":" in s:
            time_occ = s[:8]
        elif s.isdigit():
            s = s.zfill(4)
            time_occ = f"{s[:2]}:{s[2:4]}:00"
    return date_occ, time_occ

def safe_float(val):
    try:
        return float(val) if val is not None else None
    except (ValueError, TypeError):
        return None

def run_etl():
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

    for cfg in CITIES:
        print(f"[*] Fetching {cfg['city']}, {cfg['state']}...")
        try:
            req = urllib.request.Request(cfg["url"], headers={"User-Agent": "CrimeLakeETL/1.0"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                records = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"[!] Failed to fetch {cfg['city']}: {e}")
            continue

        batch = []
        for r in records:
            inc_id, raw_dt, raw_tm, dist, code, cat, prem, weap, stat, addr, lat, lon = cfg["map"](r)
            if not inc_id:
                continue
            date_occ, time_occ = normalize_dt(raw_dt, raw_tm)
            batch.append((
                cfg["city"],
                cfg["state"],
                str(inc_id)[:64],
                date_occ,
                time_occ,
                str(dist)[:100] if dist else None,
                str(code)[:32] if code else None,
                str(cat)[:255] if cat else None,
                str(prem)[:255] if prem else None,
                str(weap)[:255] if weap else None,
                str(stat)[:100] if stat else None,
                str(addr)[:255] if addr else None,
                safe_float(lat),
                safe_float(lon),
            ))

        if batch:
            cursor.executemany(sql, batch)
            conn.commit()
            print(f"[+] {cfg['city']}: processed {len(batch)} rows ({cursor.rowcount} newly inserted).")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    run_etl()
