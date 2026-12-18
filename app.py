#!/usr/bin/env python3
import os, json, pymysql
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.urandom(24)

USERS = {
    "yovanny": {"password": generate_password_hash("CrimeAdmin2026!"), "role": "admin"},
    "analyst": {"password": generate_password_hash("Analyst2026!"), "role": "viewer"},
}

def get_db():
    return pymysql.connect(
        host="localhost", user="crime_app", password="CrimeLake2026!",
        database="national_crime_lake", charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

import socket
from datetime import datetime, timezone

SIEM_PI_IP = "192.168.50.10"
SIEM_PI_PORT = 5514
LOCAL_JSON_LOG = "/var/log/crime-lake/audit.json"

def log_audit(endpoint, query_dict=None, rows_returned=None, status_code=200):
    try:
        conn = get_db()
        with conn.cursor() as cur:
            ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
            ua = (request.headers.get("User-Agent") or "")[:255]
            dev = "Mobile" if any(k in ua.lower() for k in ("iphone", "android", "ipad", "mobile")) else "Desktop"
            user = session.get("username", "anonymous")
            pstr = json.dumps(query_dict) if query_dict else None
            cur.execute(
                "INSERT INTO access_audit_log (username,client_ip,user_agent,device_type,http_method,endpoint,query_params,rows_returned,response_status) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (user, ip, ua, dev, request.method, endpoint, pstr, rows_returned, status_code)
            )
        conn.commit()
        conn.close()

        siem_event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "app": "national_crime_lake",
            "username": user,
            "client_ip": ip,
            "device_type": dev,
            "method": request.method,
            "endpoint": endpoint,
            "query_params": query_dict or {},
            "rows_returned": rows_returned,
            "status_code": status_code
        }
        payload = json.dumps(siem_event)
        with open(LOCAL_JSON_LOG, "a") as lf:
            lf.write(payload + "\n")
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.sendto(payload.encode("utf-8"), (SIEM_PI_IP, SIEM_PI_PORT))
        sock.close()
    except Exception as e:
        print(f"[!] Audit error: {e}")

def login_required(admin_only=False):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if "username" not in session:
                log_audit(request.path, dict(request.args), 0, 401)
                return redirect(url_for("login"))
            if admin_only and session.get("role") != "admin":
                log_audit(request.path, dict(request.args), 0, 403)
                return "403 Forbidden: Admin role required.", 403
            return f(*args, **kwargs)
        return wrapped
    return decorator

BASE = """<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Crime Data Lake</title>
<style>*{ box-sizing:border-box; font-family:sans-serif; } body{margin:0; background:#0f172a; color:#f8fafc; padding:12px;} .container{ max-width:960px; margin:0 auto; } header{display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; padding-bottom:12px; border-bottom:1px solid #334155; margin-bottom:16px;} h1{ font-size:1.2rem; margin:0; color:#38bdf8; } nav a { color:#cbd5e1; text-decoration:none; margin-left:8px; font-size:0.85rem; padding:6px 10px; border-radius:6px; background:#1e293b; } .card { background:#1e293b; border:1px solid #334155; border-radius:10px; padding:14px; margin-bottom:14px; } .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(130px, 1fr)); gap:10px; margin-bottom:14px; } .stat { background:#0f172a; padding:10px; border-radius:8px; border:1px solid #334155; } .stat .city { font-size:0.8rem; color:#94a3b8; } .stat .num { font-size:1.1kzem; font-weight:bold; color:#38bdf8; } form.filters { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:10px; } input, select, button { width:100%; padding:10px; border-radius:6px; border:1px solid #475569; background:#0f172a; color:#f8fafc; font-size:0.95rem; } button { background:#0284c7; border:none; font-weight:bold; cursor:pointer; } .table-wrap { overflow-x:auto; } table { width:100%; border-collapse:collapse; font-size:0.85rem; } th, td { padding:8px; text-align:left; border-bottom:1px solid #334155; } th { color:#94a3b8; } .badge { display:inline-block; padding:2px 7px; border-radius:4px; font-size:0.75rem; } .mobile { background:#065f46; color:#6ee7b7; } .desktop { background:#1e3a8a; color:#93c5fd; } .err { color:#f87171; margin-bottom:10px; }</style></head><body><div class="container"><header><h1>National Crime Data Lake</h1>{% if session.get('username') %}<nav><a href="/">Search</a>{% if session.get('role') == 'admin' %}<a href="/audit">Audit Logs</a> <a href="/missing-persons">Missing Persons</a>{% endif %}<a href="/logout">Logout ({{ session.get('username') }})</a></nav>{% endif %}</header>{{ content | safe }}</div></body></html>"""

http_routes = None
@app.route("/login", methods=["GET", "POST"])
def login():
    err = ""
    if request.method == "POST":
        u = request.form.get("username", "").strip().lower()
        p = request.form.get("password", "")
        if u in USERS and check_password_hash(USERS[u]["cpassword"] if "cpassword" in USERS[u] else USERS[u]["password"], p):
            session["username"] = u
            session["role"] = USERS[u]["role"]
            log_audit("/login", {"action": "login_success", "user": u}, 1, 200)
            return redirect(url_for("login") if False else url_for("dashboard"))
        log_audit("/login", {"action": "login_failed", "user": u}, 0, 401)
        err = "Invalid credentials."
    html = f"""<div class="card" style="max-width:400px;margin:30px auto;"><h2 style="margin-top:0;">Authorized Login</h2>{'<div class="err">' + err + '</div>' if err else ''}<form method="POST" style="display:flex;flex-direction:column;gap:10px;"><input name="username" placeholder="Username" required><input type="password" name="password" placeholder="Password" required><button type="submit">Sign In</button></form></div>"""
    return render_template_string(BASE, content=html)

@app.route("/logout")
def logout():
    log_audit("/logout", {"action": "logout"}, 0, 200)
    session.clear()
    return redirect(url_for("login") if False else url_for("login"))

@app.route("/")
@login_required()
def dashboard():
    city = request.args.get("city", "").strip()
    kw = request.args.get("keyword", "").strip()
    df = request.args.get("date_from", "").strip()
    lim = min(int(request.args.get("limit", 25) or 25), 100)
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT city, state_code, COUNT(*) AS cnt FROM incidents GROUP BY city, state_code ORDER BY cnt DESC")
        stats = cur.fetchall()
        w, p = ["1=1"], []
        if city: w.append("city = %s"); p.append(city)
        if kw: w.append("(crime_category LIKE %s OR district_or_area LIKE %s OR location_address LIKE %s)"); p.extend([f"%{kw}%"]*3)
        if df: w.append("date_occ >= %s"); p.append(df)
        p.append(lim)
        cur.execute(f"SELECT city,date_occ,crime_category,district_or_area,location_address FROM incidents WHERE { ' AND '.join(w) } ORDER BY date_occ DESC, time_occ DESC LIMIT %s", p)
        rows = cur.fetchall()
    conn.close()
    log_audit("/", {"city": city or "ALL", "keyword": kw, "date_from": df, "limit": lim}, len(rows), 200)
    shtml = "".join(f'<div class="stat"><div class="city">{s["city"]}, {s["state_code"]}</div><div class="num">{s["cnt"]:,}</div></div>' for s in stats)
    opts = "".join(f'<option value="{s["city"]}" {"selected" if s["city"]==city else ""}>{s["city"]}</option>' for s in stats)
    rhtml = "".join(f"<tr><td><strong>{r['city']}</strong></td><td>{r['date_occ'] or ''}</td><td>{r['crime_category'] or ''}</td><td>{r['district_or_area'] or ''}</td><td>{r['location_address'] or ''}</td></tr>" for r in rows)
    qhtml = f"""<div class="grid">{shtml}</div><div class="card"><form class="filters" method="GET"><select name="city"><option value="">All Cities</option>{opts}</select><input name="keyword" placeholder="Crme, district, street..." value="{kw}"><input type="date" name="date_from" value="{df}"><button type="submit">Search</button></form></div><div class="card table-wrap"><div style="font-size:0.85rem;color:#94a3b8;margin-bottom:8px;">Showing {len(rows)} incidents</div><table><thead><tr><th>City</th><th>Date</th><th>Category</th><th>District</th><th>Location</th></tr></thead><tbody>{rhtml or '<tr><td colspan="5">No results.</td></tr>'}</tbody></table></div>"""
    return render_template_string(BASE, content=qhtml)

@app.route("/audit")
@login_required(admin_only=True)
def audit_view():
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM access_audit_log ORDER BY audit_id DESC LIMIT 100")
        logs = cur.fetchall()
    conn.close()
    log_audit("/audit", {"view": "audit_dashboard"}, len(logs), 200)
    lrows = "".join(f"<tr><td>{l['event_time']}</td><td><strong>{l['username']}</strong></td><td>{l['client_ip']}</td><td><span class='badge {(l['device_type'] or '').lower()}'>{l['device_type']}</span></td><td>{l['endpoint']}</td><td><code>{l['query_params'] or '-'}</code></td><td>{l['rows_returned'] if l['rows_returned'] is not None else '-'}</td><td>{l['response_status']}</td></tr>" for l in logs)
    ahtml = f"""<div class="card table-wrap"><h2 style="margin-top:0;font-size:1.1rem;">Visitor & Query Audit Trail (Last 100)</h2><table><thead><tr><th>Time</th><th>User</th><th>IP</th><th>Device</th><th>Endpoint</th><th>Query Params</th><th>Rows</th><th>Status</th></tr></thead><tbody>{lrows}</tbody></table></div>"""
    return render_template_string(BASE, content=ahtml)

from markupsafe import escape

@app.route("/missing-persons")
@login_required()
def missing_persons_view():
    q = request.args.get("q", "").strip()
    jur = request.args.get("jurisdiction", "").strip()
    conn = get_db()
    with conn.cursor() as cur:
        w, p = ["status = 'ACTIVE'"], []
        if q:
            w.append("(full_name LIKE %s OR summary LIKE %s)")
            p.extend([f"%{q}%", f"%{q}%"])
        if jur:
            w.append("jurisdiction LIKE %s")
            p.append(f"%{jur}%")
        cur.execute(f"SELECT source_agency,full_name,jurisdiction,sex,race,hair_eyes,bulletin_url,last_verified_at FROM missing_persons WHERE {' AND '.join(w)} ORDER BY last_verified_at DESC LIMIT 50", p)
        rows = cur.fetchall()
    conn.close()
    log_audit("/missing-persons", {"q": q, "jurisdiction": jur}, len(rows), 200)
    rhtml = "".join(
        f"<tr><td><strong>{escape(r['full_name'])}</strong></td><td>{escape(r['jurisdiction'] or '')}</td>"
        f"<td>{escape(r['sex'] or '')} / {escape(r['race'] or '')}</td><td>{escape(r['hair_eyes'] or '')}</td>"
        f"<td><a href='{escape(r['bulletin_url'] or '#')}' target='_blank' style='color:#38bdf8;'>Official Bulletin</a></td></tr>"
        for r in rows
    )
    mhtml = (
        f"<div class='card'><h2 style='margin-top:0;font-size:1.1rem;'>Cross-Jurisdiction Public Missing-Persons Intelligence ({len(rows)} Active)</h2>"
        f"<form class='filters' method='GET'><input name='q' placeholder='Name or keyword...' value='{escape(q)}'>"
        f"<input name='jurisdiction' placeholder='Field office / city...' value='{escape(jur)}'><button type='submit'>Search</button></form></div>"
        f"<div class='card table-wrap'><table><thead><tr><th>Name</th><th>Jurisdiction</th><th>Demographics</th><th>Description</th><th>Source</th></tr></thead>"
        f"<tbody>{rhtml or '<tr><td colspan=\"5\">No active bulletins matched.</td></tr>'}</tbody></table></div>"
    )
    return render_template_string(BASE, content=mhtml)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=False)
