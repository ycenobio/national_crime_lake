#!/usr/bin/env python3
import json, urllib.request, pymysql
from datetime import datetime, timezone

FBI_API = "https://api.fbi.gov/wanted/v1/list?poster_classification=missing"

def get_db():
    return pymysql.connect(
        host="localhost", user="crime_app", password="CrimeLake2026!",
        database="national_crime_lake", charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

def fetch_fbi_missing():
    req = urllib.request.Request(FBI_API, headers={"User-Agent": "CrimeLake-PublicIntel-ETL/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:  # nosec B310
        return json.loads(resp.read().decode("utf-8")).get("items", [])

def sync():
    items = fetch_fbi_missing()
    sync_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    upserted = 0
    with conn.cursor() as cur:
        for it in items:
            uid = (it.get("uid") or "")[:128]
            name = (it.get("title") or "UNKNOWN")[:255]
            offices = ", ".join(it.get("field_offices") or [])[:128] or "FBI National"
            state = (offices.split(",")[0].strip().upper())[:16]
            dates = it.get("dates_of_birth_used") or []
            sex = (it.get("sex") or "")[:32]
            race = (it.get("race") or "")[:64]
            he = f"Hair: {it.get('hair') or 'N/A'}, Eyes: {it.get('eyes') or 'N/A'}"[:128]
            url = (it.get("url") or "")[:512]
            desc = (it.get("description") or it.get("details") or "")[:1000]
            cur.execute("""
                INSERT INTO missing_persons
                  (source_agency, external_case_id, full_name, jurisdiction, state_code, sex, race, hair_eyes, status, bulletin_url, summary, last_verified_at)
                VALUES ('FBI_PUBLIC_API', %s, %s, %s, %s, %s, %s, %s, 'ACTIVE', %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                  full_name=VALUES(full_name), jurisdiction=VALUES(jurisdiction), status='ACTIVE', summary=VALUES(summary), last_verified_at=%s
            """, (uid, name, offices, state, sex, race, he, url, desc, sync_ts, sync_ts))
            upserted += 1
        cur.execute("DELETE FROM missing_persons WHERE source_agency='FBI_PUBLIC_API' AND last_verified_at < %s", (sync_ts,))
        purged = cur.rowcount
    conn.commit()
    conn.close()
    print(f"[ETL] Synced {upserted} active FBI missing-person records; purged {purged} resolved cases.")

if __name__ == "__main__":
    sync()
