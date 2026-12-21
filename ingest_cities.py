import json
import os
import urllib.parse
import urllib.request
from datetime import datetime

try:
    import mysql.connector as db_driver
except ImportError:
    try:
        import pymysql as db_driver
    except ImportError:
        import mariadb as db_driver

CITY_FEEDS = [
    {"source_agency": "LAPD", "city": "Los Angeles", "state_code": "CA", "domain": "data.lacity.org", "dataset_id": "2nrs-mtv8", "limit": 250},
    {"source_agency": "CPD", "city": "Chicago", "state_code": "IL", "domain": "data.cityofchicago.org", "dataset_id": "ijzp-q8t2", "limit": 250},
    {"source_agency": "NYPD", "city": "New York", "state_code": "NY", "domain": "data.cityofnewyork.us", "dataset_id": "5uac-w243", "limit": 250},
    {"source_agency": "SPD", "city": "Seattle", "state_code": "WA", "domain": "data.seattle.gov", "dataset_id": "tazs-3rd5", "limit": 250},
    {"source_agency": "APD", "city": "Austin", "state_code": "TX", "domain": "data.austintexas.gov", "dataset_id": "fdj4-gpfu", "limit": 250},
]

def parse_dt(raw_val: str | None) -> str | None:
    if not raw_val:
        return None
    cleaned = str(raw_val).strip().replace("Z", "")
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y"):
        try:
            return datetime.strptime(cleaned[:26], fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return None

def safe_float(val) -> float | None:
    try:
        num = float(val)
        return None if num == 0.0 else round(num, 7)
    except (TypeError, ValueError):
        return None

def fetch_socrata_rows(domain: str, dataset_id: str, limit: int = 250) -> list[dict]:
    params = urllib.parse.urlencode({"$limit": limit})
    endpoint = f"https://{domain}/resource/{dataset_id}.json?{params}"
    req = urllib.request.Request(endpoint, headers={"User-Agent": "curl/8.5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310
        raw_body = resp.read().decode("utf-8").strip()
        data = json.loads(raw_body) if raw_body else []
        return data if isinstance(data, list) else []

def normalize_row(feed: dict, row: dict) -> tuple | None:
    agency = feed["source_agency"]
    if agency == "LAPD":
        ext_id = row.get("dr_no") or row.get("uniquenibrno") or row.get("caseno")
        if not ext_id:
            return None
        occurred = parse_dt(row.get("date_occ"))
        reported = parse_dt(row.get("date_rptd")) or occurred
        category = (row.get("crm_cd_desc") or row.get("crime_against") or "GENERAL")[:128]
        desc = (row.get("crm_cd_desc") or row.get("premis_desc") or "Unspecified Offense")[:255]
        area = (row.get("area_name") or "Los Angeles")[:128]
        lat, lon = safe_float(row.get("lat")), safe_float(row.get("lon"))
        status = (row.get("status_desc") or "REPORTED")[:64]
    elif agency == "CPD":
        ext_id = row.get("id") or row.get("case_number")
        if not ext_id:
            return None
        occurred = parse_dt(row.get("date"))
        reported = parse_dt(row.get("updated_on")) or occurred
        category = (row.get("primary_type") or "GENERAL")[:128]
        desc = (row.get("description") or category)[:255]
        district = str(row.get("district") or "").strip()
        area = (f"District {district}" if district else row.get("block") or "Chicago")[:128]
        lat, lon = safe_float(row.get("latitude")), safe_float(row.get("longitude"))
        status = "ARREST_MADE" if row.get("arrest") is True else "OPEN"
    elif agency == "NYPD":
        ext_id = row.get("cmplnt_num")
        if not ext_id:
            return None
        occurred = parse_dt(row.get("cmplnt_fr_dt"))
        reported = parse_dt(row.get("rpt_dt")) or occurred
        category = (row.get("law_cat_cd") or row.get("ofns_desc") or "GENERAL")[:128]
        desc = (row.get("ofns_desc") or row.get("pd_desc") or "Unspecified Complaint")[:255]
        area = (row.get("boro_nm") or "New York City")[:128]
        lat, lon = safe_float(row.get("latitude")), safe_float(row.get("longitude"))
        status = (row.get("crm_atpt_cptd_cd") or "COMPLETED")[:64]
    elif agency == "SPD":
        ext_id = row.get("offense_id") or row.get("report_number")
        if not ext_id:
            return None
        occurred = parse_dt(row.get("offense_date") or row.get("offense_start_datetime"))
        reported = parse_dt(row.get("report_datetime")) or occurred
        category = (row.get("offense_sub_category") or row.get("offense_parent_group") or "GENERAL")[:128]
        desc = (row.get("offense") or row.get("nibrs_crime_against_category") or category)[:255]
        nb = str(row.get("neighborhood") or "").strip(); pr = str(row.get("precinct") or "").strip(); area = (nb if nb and nb != "-" else f"Precinct {pr}" if pr and pr != "-" else "Seattle")[:128]
        lat, lon = safe_float(row.get("latitude")), safe_float(row.get("longitude"))
        status = "REPORTED"
    elif agency == "APD":
        ext_id = row.get("incident_report_number")
        if not ext_id:
            return None
        occurred = parse_dt(row.get("occ_date_time") or row.get("occ_date"))
        reported = parse_dt(row.get("rep_date_time") or row.get("rep_date")) or occurred
        category = (row.get("category_description") or row.get("crime_type") or "GENERAL")[:128]
        desc = (row.get("crime_type") or category)[:255]
        sector = str(row.get("sector") or "").strip()
        district = str(row.get("district") or "").strip()
        area = (f"Sector {sector}" if sector else f"District {district}" if district else "Austin")[:128]
        lat, lon = safe_float(row.get("latitude")), safe_float(row.get("longitude"))
        raw_cl = str(row.get("clearance_status") or "").strip().upper()
        status = {"C": "CLEARED_BY_ARREST", "O": "CLEARED_BY_EXCEPTION", "N": "NOT_CLEARED"}.get(raw_cl, raw_cl or "OPEN")[:64]
    else:
        return None
    return (agency, str(ext_id)[:128], feed["city"], feed["state_code"], occurred, reported, category, desc, area, lat, lon, status)

def main():
    conn = db_driver.connect(host="localhost", user="crime_app", password=os.environ.get("CRIME_DB_PASS", "CrimeLake2026!"), database="national_crime_lake")
    cursor = conn.cursor()
    insert_sql = "INSERT IGNORE INTO crime_incidents (source_agency, external_incident_id, city, state_code, occurred_at, reported_at, crime_category, crime_description, location_area, latitude, longitude, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
    for feed in CITY_FEEDS:
        agency, city = feed["source_agency"], feed["city"]
        print(f"[*] Fetching {city} ({agency}) records...")
        try:
            raw_rows = fetch_socrata_rows(feed["domain"], feed["dataset_id"], feed["limit"])
        except Exception as exc:
            print(f"[!] Failed fetching {city}: {exc}")
            continue
        normalized = [r for raw in raw_rows if (r := normalize_row(feed, raw)) is not None]
        if normalized:
            cursor.executemany(insert_sql, normalized)
            conn.commit()
            print(f"[+] {city} ({agency}): fetched {len(raw_rows)}, inserted {cursor.rowcount} new rows.")
    cursor.close()
    conn.close()

if __name__ == "__main__":
    main()
