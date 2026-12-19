import html, os
from functools import wraps
from flask import Flask, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
import pymysql
from pymysql.cursors import DictCursor

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "NationalCrimeLake-Sprint9-SecretKey!")

USERS = {
    "yovanny": {"password": generate_password_hash("CrimeAdmin2026!"), "role": "admin"},
    "analyst": {"password": generate_password_hash("Analyst2026!"), "role": "viewer"},
}

def get_db():
    return pymysql.connect(
        host="localhost",
        user="crime_app",
        password=os.environ.get("CRIME_DB_PASS", "CrimeLake2026!"),
        database="national_crime_lake",
        cursorclass=DictCursor,
        autocommit=True,
    )

def log_audit(action_type, dataset_target="ALL", search_terms=None, viewed_record_id=None, result_count=0):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "127.0.0.1")[:45]
    ua = (request.headers.get("User-Agent") or "Unknown")[:255]
    dev = "Mobile" if any(k in ua.lower() for k in ("mobile", "android", "iphone", "ipad")) else "Desktop"
    user = session.get("user", "anonymous")[:64]
    ep = f"{action_type}:{request.path}"[:255]
    qparams = f"target={dataset_target} | terms={search_terms or '-'} | rec_id={viewed_record_id or '-'}"
    try:
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO access_audit_log (username, client_ip, user_agent, device_type, http_method, endpoint, query_params, rows_returned, response_status) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (user, ip, ua, dev, request.method, ep, qparams, result_count, 200),
            )
        conn.close()
    except Exception as exc:
        app.logger.error(f"Audit error: {exc}")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def el(tag, content="", attrs=""):
    a = f" {attrs}" if attrs else ""
    return f"\x3c{tag}{a}\x3e{content}\x3c/{tag}\x3e"

def wrap_page(body_html):
    nav = ""
    if session.get("user"):
        nav = el("nav", " | ".join([
            el("a", "Search", f'href="{url_for("index")}"'),
            el("a", "Audit Log", f'href="{url_for("audit_view")}"'),
            el("a", "Logout", f'href="{url_for("logout")}"'),
        ]))
    css = "body{font-family:sans-serif;background:#0f172a;color:#f8fafc;margin:0}header{background:#020617;padding:14px;display:flex;justify-content:space-between}a,th{color:#38bdf8}.box{max-width:900px;margin:auto;padding:16px}.card{background:#1e293b;border:1px solid #334155;border-radius:8px;padding:14px;margin-bottom:12px}input,select,button{padding:9px;margin:4px 2px;border-radius:6px;border:1px solid #334155;background:#0f172a;color:#fff}button{background:#38bdf8;color:#020617;font-weight:bold;cursor:pointer}table{width:100%;border-collapse:collapse}th,td{padding:8px;border-bottom:1px solid #334155;text-align:left}"
    head = el("head", el("meta", "", 'name="viewport" content="width=device-width,initial-scale=1"') + el("title", "Crime Lake") + el("style", css))
    hdr = el("header", el("strong", "National Crime & Missing-Persons Lake") + nav)
    return "\x3c!doctype html\x3e" + el("html", head + el("body", hdr + el("div", body_html, 'class="box"')))

@app.route("/login", methods=["GET", "POST"])
def login():
    err = ""
    if request.method == "POST":
        u, p = request.form.get("username", "").strip(), request.form.get("password", "")
        if u in USERS and check_password_hash(USERS[u]["password"], p):
            session["user"] = u
            log_audit("PAGE_VISIT", "ALL", "LOGIN_SUCCESS", None, 0)
            return redirect(url_for("index"))
        err = el("p", "Invalid credentials", 'style="color:#f87171"')
    form = el("form", el("input", "", 'name="username" placeholder="Username" required') + el("input", "", 'type="password" name="password" placeholder="Password" required') + el("button", "Sign In", 'type="submit"'), 'method="POST"')
    return wrap_page(el("div", el("h2", "Authorized Login") + err + form, 'class="card"'))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    city = request.args.get("city", "").strip()
    dataset = request.args.get("dataset", "ALL").upper()
    conn = get_db()
    results = []
    with conn.cursor() as cur:
        if dataset in ("ALL", "CRIME"):
            sql, params = "SELECT id,source_agency,city,state_code,occurred_at,crime_category,crime_description,location_area FROM crime_incidents WHERE 1=1", []
            if city:
                sql += " AND city=%s"
                params.append(city)
            if q:
                sql += " AND (crime_category LIKE %s OR crime_description LIKE %s OR location_area LIKE %s)"
                params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
            cur.execute(sql + " ORDER BY occurred_at DESC LIMIT 30", params)
            for r in cur.fetchall():
                results.append(("CRIME", r["id"], f"[{r['source_agency']}] {r['crime_category']} - {r['crime_description']}", f"{r['city']}, {r['state_code']} | {r['occurred_at']}"))
        if dataset in ("ALL", "MISSING_PERSONS"):
            if q:
                like_q = f"%{q}%"
                cur.execute("SELECT id, source_agency, full_name, jurisdiction, state_code, date_missing FROM missing_persons WHERE full_name LIKE %s OR jurisdiction LIKE %s LIMIT 20", (like_q, like_q))
            else:
                cur.execute("SELECT id, source_agency, full_name, jurisdiction, state_code, date_missing FROM missing_persons LIMIT 20")
            for r in cur.fetchall():
                results.append(("MISSING_PERSONS", r["id"], f"[{r['source_agency']}] {r['full_name']}", f"{r['jurisdiction'] or 'N/A'}, {r['state_code'] or ''} | Missing: {r['date_missing'] or 'N/A'}"))
    conn.close()
    log_audit("SEARCH_QUERY" if (q or city or dataset != "ALL") else "PAGE_VISIT", dataset, f"q={q or '*'}|city={city or 'ALL'}" if (q or city or dataset != "ALL") else None, None, len(results))
    copts = "".join(el("option", l, f'value="{v}"' + (" selected" if city == v else "")) for v, l in [("", "All Cities"), ("Chicago", "Chicago"), ("Los Angeles", "Los Angeles"), ("New York", "New York")])
    dopts = "".join(el("option", l, f'value="{v}"' + (" selected" if dataset == v else "")) for v, l in [("ALL", "All Datasets"), ("CRIME", "Crime"), ("MISSING_PERSONS", "Missing Persons")])
    sform = el("div", el("form", el("input", "", f'name="q" value="{html.escape(q)}" placeholder="Search..."') + el("select", copts, 'name="city"') + el("select", dopts, 'name="dataset"') + el("button", "Search", 'type="submit"'), 'method="GET"'), 'class="card"')
    cards = [el("p", f"Showing {len(results)} records (audit-logged).")] + [el("div", el("strong", html.escape(t)) + el("p", html.escape(m)) + el("a", "Inspect Record", f'href="{url_for("record_detail", dataset=d.lower(), rec_id=i)}"'), 'class="card"') for d, i, t, m in results]
    return wrap_page(sform + "".join(cards))

@app.route("/record/\x3cdataset\x3e/\x3cint:rec_id\x3e")
@login_required
def record_detail(dataset, rec_id):
    ds = dataset.upper()
    conn = get_db()
    with conn.cursor() as cur:
        if ds == "CRIME":
            cur.execute("SELECT * FROM crime_incidents WHERE id=%s", (rec_id,))
        else:
            cur.execute("SELECT * FROM missing_persons WHERE id=%s", (rec_id,))
        row = cur.fetchone()
    conn.close()
    log_audit("RECORD_VIEW", "CRIME" if ds == "CRIME" else "MISSING_PERSONS", None, rec_id, 1 if row else 0)
    if not row:
        return wrap_page(el("div", "Not found", 'class="card"')), 404
    trows = "".join(el("tr", el("th", html.escape(str(k))) + el("td", html.escape(str(v)))) for k, v in row.items())
    return wrap_page(el("div", el("a", "Back", f'href="{url_for("index")}"') + el("h2", f"{ds} #{rec_id}") + el("table", trows), 'class="card"'))

@app.route("/audit")
@login_required
def audit_view():
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM access_audit_log ORDER BY audit_id DESC LIMIT 50")
        logs = cur.fetchall()
    conn.close()
    hdr = el("tr", "".join(el("th", h) for h in ["Time", "User", "IP", "Device", "Endpoint", "Details", "Rows"]))
    rows = "".join(el("tr", "".join(el("td", html.escape(str(r[k] or "-"))) for k in ["event_time", "username", "client_ip", "device_type", "endpoint", "query_params", "rows_returned"])) for r in logs)
    return wrap_page(el("div", el("h2", "Audit Log") + el("table", hdr + rows), 'class="card"'))

@app.route("/api/search")
def api_search():
    q, city = request.args.get("q", "").strip(), request.args.get("city", "").strip()
    conn = get_db()
    with conn.cursor() as cur:
        sql, params = "SELECT id,source_agency,external_incident_id,city,state_code,occurred_at,crime_category,crime_description,location_area FROM crime_incidents WHERE 1=1", []
        if city:
            sql += " AND city=%s"
            params.append(city)
        if q:
            sql += " AND (crime_category LIKE %s OR crime_description LIKE %s)"
            params.extend([f"%{q}%", f"%{q}%"])
        cur.execute(sql + " ORDER BY occurred_at DESC LIMIT 25", params)
        rows = cur.fetchall()
    conn.close()
    log_audit("SEARCH_QUERY", "CRIME", f"API:q={q or '*'}|city={city or 'ALL'}", None, len(rows))
    return jsonify({"count": len(rows), "results": rows})

if __name__ == "__main__":
    app.run(host=os.environ.get("FLASK_HOST", "127.0.0.1"), port=5000, debug=False)
