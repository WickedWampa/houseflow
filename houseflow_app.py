from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
import sqlite3
from datetime import datetime, date
import os
import uvicorn
import hashlib
import secrets

APP_TITLE = "HouseFlow"
HOUSE_NAME = "New Life Sober Living"
RENT_AMOUNT = 200

DB_PATH = "/var/data/houseflow.db"
SESSION_SECRET = os.environ.get("SESSION_SECRET", "change-this-now")
MANAGER_USERNAME = os.environ.get("MANAGER_USERNAME", "manager")
MANAGER_PASSWORD = os.environ.get("MANAGER_PASSWORD", "houseflow123")
CHOREBOSS_USERNAME = os.environ.get("CHOREBOSS_USERNAME", "choreboss")
CHOREBOSS_PASSWORD = os.environ.get("CHOREBOSS_PASSWORD", "chores123")

BEDS = [
    "B-1", "B-2", "B-3",
    "1-1-A", "1-1-B",
    "1-2-A", "1-2-B",
    "2-1-A", "2-1-B",
    "2-2-A", "2-2-B",
    "M-1"
]

DAY_ORDER = {
    "Sunday": 0,
    "Monday": 1,
    "Tuesday": 2,
    "Wednesday": 3,
    "Thursday": 4,
    "Friday": 5,
    "Saturday": 6,
}
DAYS = list(DAY_ORDER.keys())
CHORE_LAYOUT = {
    "First Floor": ["Kitchen", "Bathroom", "Living Room", "Trash"],
    "Second Floor": ["Kitchen", "Bathroom", "Living Room", "Trash"],
    "Basement": ["Basement", "Kitchen", "Bathroom"],
}

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET)


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def column_exists(conn, table_name, column_name):
    cols = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(col["name"] == column_name for col in cols)


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200000).hex()
    return f"{salt}${hashed}"


def verify_password(password: str, password_hash: str) -> bool:
    if not password_hash or "$" not in password_hash:
        return False
    salt, saved_hash = password_hash.split("$", 1)
    check_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200000).hex()
    return secrets.compare_digest(saved_hash, check_hash)


def get_setting(conn, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn, key: str, value: str):
    conn.execute(
        "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )


def ensure_default_chores(conn):
    current_week = get_setting(conn, "current_chore_week", "A") or "A"
    for week_type in ["A", "B"]:
        for floor, chores in CHORE_LAYOUT.items():
            for chore in chores:
                for day in DAYS:
                    row = conn.execute(
                        "SELECT id FROM chores WHERE week_type=? AND floor=? AND chore=? AND day=?",
                        (week_type, floor, chore, day),
                    ).fetchone()
                    if not row:
                        conn.execute(
                            "INSERT INTO chores(week_type, floor, chore, day, resident, status, note) VALUES(?,?,?,?,?,?,?)",
                            (week_type, floor, chore, day, "", "Pending", ""),
                        )
    set_setting(conn, "current_chore_week", current_week)


def init():
    conn = db()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE,
        password TEXT,
        password_hash TEXT,
        role TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS residents(
        id INTEGER PRIMARY KEY,
        name TEXT,
        bed TEXT UNIQUE,
        phone TEXT,
        sobriety_date TEXT,
        manager_notes TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS rent(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        amount INTEGER,
        status TEXT,
        created_at TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS supplies(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        item TEXT,
        status TEXT,
        created_at TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS overnights(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        date_out TEXT,
        date_in TEXT,
        status TEXT,
        created_at TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS checkins(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        status TEXT,
        time TEXT,
        note TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS drugtests(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        result TEXT,
        notes TEXT,
        date TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY,
        title TEXT,
        event_type TEXT,
        event_date TEXT,
        event_time TEXT,
        details TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS meetings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day TEXT NOT NULL,
        time TEXT NOT NULL,
        title TEXT NOT NULL,
        location TEXT DEFAULT '',
        chairperson TEXT DEFAULT '',
        notes TEXT DEFAULT ''
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS chores(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        week_type TEXT NOT NULL,
        floor TEXT NOT NULL,
        chore TEXT NOT NULL,
        day TEXT NOT NULL,
        resident TEXT DEFAULT '',
        status TEXT DEFAULT 'Pending',
        note TEXT DEFAULT ''
    )
    """)

    if not column_exists(conn, "users", "password_hash"):
        conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
    if not column_exists(conn, "residents", "phone"):
        conn.execute("ALTER TABLE residents ADD COLUMN phone TEXT")
    if not column_exists(conn, "residents", "sobriety_date"):
        conn.execute("ALTER TABLE residents ADD COLUMN sobriety_date TEXT")
    if not column_exists(conn, "residents", "manager_notes"):
        conn.execute("ALTER TABLE residents ADD COLUMN manager_notes TEXT")
    if not column_exists(conn, "rent", "created_at"):
        conn.execute("ALTER TABLE rent ADD COLUMN created_at TEXT")
    if not column_exists(conn, "supplies", "created_at"):
        conn.execute("ALTER TABLE supplies ADD COLUMN created_at TEXT")
    if not column_exists(conn, "overnights", "created_at"):
        conn.execute("ALTER TABLE overnights ADD COLUMN created_at TEXT")
    if not column_exists(conn, "checkins", "status"):
        conn.execute("ALTER TABLE checkins ADD COLUMN status TEXT")

    conn.commit()

    users = conn.execute("SELECT * FROM users").fetchall()
    for u in users:
        if u["password"] and not u["password_hash"]:
            conn.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(u["password"]), u["id"]))

    def seed_user(username, password, role):
        row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if not row:
            conn.execute(
                "INSERT INTO users(username, password, password_hash, role) VALUES(?,?,?,?)",
                (username, None, hash_password(password), role),
            )
        elif not row["password_hash"]:
            conn.execute(
                "UPDATE users SET password_hash=?, role=? WHERE username=?",
                (hash_password(password), role, username),
            )

    seed_user(MANAGER_USERNAME, MANAGER_PASSWORD, "manager")
    seed_user(CHOREBOSS_USERNAME, CHOREBOSS_PASSWORD, "choreboss")

    ensure_default_chores(conn)
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init()


def current_role(request: Request) -> str:
    return request.session.get("role", "")


def has_role(request: Request, roles):
    return current_role(request) in roles


def is_manager(request: Request) -> bool:
    return has_role(request, ["manager"])


def can_manage_chores(request: Request) -> bool:
    return has_role(request, ["manager", "choreboss"])


def current_user(request: Request) -> str:
    return request.session.get("username", "")


def manager_required(request: Request):
    if not is_manager(request):
        return RedirectResponse("/login", status_code=303)
    return None


def choreboss_required(request: Request):
    if not can_manage_chores(request):
        return RedirectResponse("/login", status_code=303)
    return None


def parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except Exception:
        return None


def anniversary_text(value):
    d = parse_date(value) if value else None
    if not d:
        return ""
    days = (date.today() - d).days
    if days < 0:
        return "Future date"
    years = days // 365
    extra = days % 365
    return f"{years}y {extra}d" if years > 0 else f"{days} days"


def next_anniversary_info(value):
    d = parse_date(value) if value else None
    if not d:
        return ("", 999999)
    today = date.today()
    try:
        this_year = date(today.year, d.month, d.day)
    except ValueError:
        this_year = date(today.year, 2, 28)
    if this_year < today:
        try:
            next_anniv = date(today.year + 1, d.month, d.day)
        except ValueError:
            next_anniv = date(today.year + 1, 2, 28)
    else:
        next_anniv = this_year
    days_until = (next_anniv - today).days
    years = next_anniv.year - d.year
    label = f"Today: {years} year{'s' if years != 1 else ''}" if days_until == 0 else f"In {days_until} day{'s' if days_until != 1 else ''}: {years} year{'s' if years != 1 else ''}"
    return (label, days_until)


def status_badge(status: str) -> str:
    if not status:
        return '<span class="pill muted">Unknown</span>'
    s = status.lower()
    css = {
        "pending": "pending",
        "approved": "approved",
        "denied": "denied",
        "due": "due",
        "paid": "paid",
        "negative": "approved",
        "positive": "denied",
        "in": "approved",
        "out": "due",
        "meeting": "info",
        "group outing": "paid",
        "anniversary": "approved",
        "house event": "muted",
        "done": "approved",
    }.get(s, "muted")
    return f'<span class="pill {css}">{status}</span>'


def resident_select(conn, name="resident", selected=""):
    residents = conn.execute("SELECT name FROM residents ORDER BY name").fetchall()
    options = ['<option value="">Select resident</option>']
    for r in residents:
        sel = " selected" if r["name"] == selected else ""
        options.append(f'<option value="{r["name"]}"{sel}>{r["name"]}</option>')
    return f'<select name="{name}" required>{"".join(options)}</select>'


def resident_options(conn, selected=""):
    residents = conn.execute("SELECT name FROM residents ORDER BY name").fetchall()
    options = ['<option value="">--</option>']
    for r in residents:
        sel = " selected" if r["name"] == selected else ""
        options.append(f'<option value="{r["name"]}"{sel}>{r["name"]}</option>')
    return "".join(options)


def get_week_rows(conn, week_type: str):
    ensure_default_chores(conn)
    rows = conn.execute(
        "SELECT * FROM chores WHERE week_type=? ORDER BY floor, chore, day",
        (week_type,),
    ).fetchall()
    return {(r["floor"], r["chore"], r["day"]): r for r in rows}


def weekly_chore_select_name(floor: str, chore: str) -> str:
    return f"weekly_resident__{floor}__{chore}".replace(" ", "_")


def build_weekly_slot_editor(conn, week_type: str) -> str:
    rows = get_week_rows(conn, week_type)
    sections = []
    for floor, chore_list in CHORE_LAYOUT.items():
        body_rows = ""
        for chore in chore_list:
            sample = rows[(floor, chore, DAYS[0])]
            field_name = weekly_chore_select_name(floor, chore)
            body_rows += (
                f"<tr>"
                f"<td><strong>{chore}</strong></td>"
                f'<td><select name="{field_name}">{resident_options(conn, sample["resident"] or "")}</select></td>'
                f"</tr>"
            )
        sections.append(
            f'<div class="card"><h2>{floor}</h2>'
            f'<table><tr><th>Chore</th><th>Assigned Resident For Week</th></tr>{body_rows}</table></div>'
        )
    return "".join(sections)


def build_daily_readonly_sections(conn, week_type: str) -> str:
    rows = get_week_rows(conn, week_type)
    sections = []
    for floor, chore_list in CHORE_LAYOUT.items():
        body_rows = ""
        for chore in chore_list:
            day_cells = ""
            for day in DAYS:
                r = rows[(floor, chore, day)]
                resident_name = r["resident"] or "--"
                status = r["status"] or "Pending"
                cell_class = "done-cell" if status == "Done" else ""
                day_cells += (
                    f'<td class="{cell_class}">'
                    f'<div><strong>{resident_name}</strong></div>'
                    f'<div>{status_badge(status)}</div>'
                    f'</td>'
                )
            body_rows += f"<tr><td><strong>{chore}</strong></td>{day_cells}</tr>"
        sections.append(
            f'<div class="card"><h2>{floor}</h2>'
            f'<table><tr><th>Chore</th>{"".join(f"<th>{d[:3]}</th>" for d in DAYS)}</tr>{body_rows}</table></div>'
        )
    return "".join(sections)


def sort_meetings(rows):
    return sorted(rows, key=lambda r: (DAY_ORDER.get(r["day"], 99), r["time"]))


def meeting_day_options(selected=""):
    return "".join(f'<option value="{d}" {"selected" if d == selected else ""}>{d}</option>' for d in DAYS)


def nav(request: Request):
    if current_role(request):
        right = f'<span class="pill info">{current_role(request).title()}: {current_user(request)}</span> <a href="/logout">Logout</a>'
    else:
        right = '<a href="/login">Login</a>'

    links = [
        '<a href="/">Dashboard</a>',
        '<a href="/residents">Residents</a>',
        '<a href="/meetings">Meetings</a>',
        '<a href="/events">Events</a>',
        '<a href="/supplies">Supplies</a>',
        '<a href="/overnights">Overnights</a>',
        '<a href="/checkin">Check In / Out</a>',
        '<a href="/chores">Chores</a>',
    ]
    if is_manager(request):
        links.extend(['<a href="/rent">Rent</a>', '<a href="/drugtests">Drug Tests</a>'])

    return f"""
    <div class=\"topbar\">
        <div>
            <h1>{APP_TITLE}</h1>
            <div class=\"sub\">{HOUSE_NAME}</div>
        </div>
        <div>{right}</div>
    </div>
    <div class=\"nav\">{' '.join(links)}</div>
    """


def layout(request: Request, title: str, body: str):
    return HTMLResponse(f"""
    <html><head>
        <title>{title}</title>
        <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
        <style>
            :root {{
                --bg-main: #090909;
                --bg-panel: #121212;
                --bg-panel-2: #181818;
                --bg-soft: #101010;
                --border: #2a2a2a;
                --border-strong: #3a3a3a;
                --text-main: #f5f5f5;
                --text-dim: #b9b9b9;
                --accent: #d8342a;
                --accent-2: #ff5a4d;
                --accent-dark: #8f1f1a;
                --success: #1f8b4c;
                --warn: #9a5a12;
                --info: #303f9f;
                --shadow: 0 12px 30px rgba(0,0,0,.35);
            }}
            * {{ box-sizing: border-box; }}
            html {{ background: var(--bg-main); }}
            body {{
                font-family: Arial, sans-serif;
                background:
                    radial-gradient(circle at top right, rgba(216,52,42,0.12), transparent 28%),
                    linear-gradient(180deg, #070707 0%, #0b0b0b 100%);
                color: var(--text-main);
                margin: 0;
                padding: 24px;
            }}
            h1, h2, h3 {{
                margin-top: 0;
                letter-spacing: .01em;
            }}
            h1 {{
                font-size: 42px;
                font-weight: 800;
                margin-bottom: 4px;
            }}
            h2 {{
                font-size: 18px;
                font-weight: 800;
                margin-bottom: 12px;
            }}
            h3 {{ font-size: 16px; font-weight: 700; }}
            a {{
                color: #ffffff;
                text-decoration: none;
                transition: color .18s ease, opacity .18s ease;
            }}
            a:hover {{ color: var(--accent-2); }}
            .topbar {{
                display:flex;
                justify-content:space-between;
                align-items:flex-start;
                gap:16px;
                flex-wrap:wrap;
                margin-bottom:18px;
                padding: 18px 22px;
                background: linear-gradient(180deg, rgba(255,255,255,.03), rgba(255,255,255,.015));
                border: 1px solid var(--border);
                border-radius: 20px;
                box-shadow: var(--shadow);
            }}
            .sub {{
                color: var(--text-dim);
                margin-top: 3px;
                font-size: 14px;
                letter-spacing: .03em;
                text-transform: uppercase;
            }}
            .nav {{
                display:flex;
                gap:10px;
                flex-wrap:wrap;
                padding: 12px;
                margin-bottom: 24px;
                background: rgba(255,255,255,.02);
                border: 1px solid var(--border);
                border-radius: 18px;
                box-shadow: var(--shadow);
            }}
            .nav a {{
                padding: 10px 14px;
                border-radius: 999px;
                border: 1px solid transparent;
                color: var(--text-dim);
                background: transparent;
                font-size: 14px;
                font-weight: 700;
            }}
            .nav a:hover {{
                color: #fff;
                background: rgba(216,52,42,.12);
                border-color: rgba(216,52,42,.25);
            }}
            .card {{
                background: linear-gradient(180deg, rgba(255,255,255,.03), rgba(255,255,255,.015));
                border: 1px solid var(--border);
                border-radius: 18px;
                padding: 20px;
                margin-bottom: 18px;
                overflow-x: auto;
                box-shadow: var(--shadow);
            }}
            .grid {{
                display:grid;
                grid-template-columns:repeat(auto-fit, minmax(220px,1fr));
                gap:14px;
            }}
            .stat {{
                background: linear-gradient(180deg, rgba(216,52,42,.08), rgba(255,255,255,.02));
                border: 1px solid var(--border);
                border-radius: 18px;
                padding: 16px;
                box-shadow: var(--shadow);
            }}
            .num {{
                font-size: 30px;
                font-weight: 800;
                color: #fff;
                margin-top: 8px;
            }}
            input, button, select, textarea {{
                background: var(--bg-soft);
                color: var(--text-main);
                border: 1px solid var(--border-strong);
                border-radius: 12px;
                padding: 10px 12px;
                margin: 4px 4px 4px 0;
                transition: border-color .18s ease, box-shadow .18s ease, transform .12s ease;
            }}
            input:focus, select:focus, textarea:focus {{
                outline: none;
                border-color: rgba(216,52,42,.85);
                box-shadow: 0 0 0 3px rgba(216,52,42,.15);
            }}
            textarea {{
                min-height: 78px;
                width: 100%;
                max-width: 560px;
            }}
            button {{
                cursor: pointer;
                background: linear-gradient(180deg, var(--accent-2), var(--accent));
                color: white;
                font-weight: 800;
                border-color: rgba(216,52,42,.55);
            }}
            button:hover {{
                transform: translateY(-1px);
                box-shadow: 0 10px 18px rgba(216,52,42,.18);
            }}
            button.danger {{
                background: linear-gradient(180deg, #dc2626, #b91c1c);
                border-color: #7f1d1d;
                color: white;
            }}
            button.alt {{
                background: linear-gradient(180deg, #2b2b2b, #1e1e1e);
                border-color: var(--border-strong);
                color: white;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
            }}
            th, td {{
                text-align:left;
                padding: 12px 10px;
                border-bottom: 1px solid var(--border);
                vertical-align: top;
            }}
            th {{
                color: #ffffff;
                font-size: 13px;
                letter-spacing: .04em;
                text-transform: uppercase;
            }}
            tr:hover td {{
                background: rgba(255,255,255,.015);
            }}
            .pill {{
                display:inline-block;
                padding:5px 10px;
                border-radius:999px;
                font-size:12px;
                font-weight:800;
                border: 1px solid transparent;
            }}
            .pending {{ background:#4a2b0d; color:#ffd79a; border-color:#7a4a17; }}
            .approved {{ background:#12381f; color:#b8f7cf; border-color:#1f8b4c; }}
            .denied {{ background:#4a1414; color:#ffc9c9; border-color:#b33131; }}
            .due {{ background:#5a1b16; color:#ffd0c8; border-color:#b84a3f; }}
            .paid {{ background:#331919; color:#ffd9d5; border-color:#7a2a23; }}
            .muted {{ background:#212121; color:#d0d0d0; border-color:#3b3b3b; }}
            .info {{ background:#1f254d; color:white; border-color:#3949ab; }}
            .small {{ color: var(--text-dim); font-size:13px; }}
            .inline {{ display:inline; }}
            .bed-open {{ color: var(--text-dim); }}
            .two-col {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
            .week-banner {{
                display:flex;
                justify-content:space-between;
                gap:12px;
                align-items:center;
                flex-wrap:wrap;
                margin-bottom:12px;
            }}
            .done-cell {{
                border-left:4px solid var(--success);
                background: rgba(31,139,76,.08);
            }}
            @media (max-width:900px) {{
                .two-col {{ grid-template-columns:1fr; }}
                body {{ padding:14px; }}
                .topbar {{ padding: 16px; }}
                .nav {{ padding: 10px; }}
                h1 {{ font-size: 34px; }}
            }}
        </style>
    </head><body>{nav(request)}{body}</body></html>
    """)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    body = """
    <div class=\"card\"><h2>Login</h2>
        <form method=\"post\" action=\"/login\">
            <input name=\"username\" placeholder=\"Username\" required>
            <input name=\"password\" type=\"password\" placeholder=\"Password\" required>
            <button>Login</button>
        </form>
    </div>
    """
    return layout(request, "Login", body)


@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = db()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
    ok = False
    if user:
        ok = verify_password(password, user["password_hash"]) if user["password_hash"] else (user["password"] == password)
    if ok:
        request.session["username"] = user["username"]
        request.session["role"] = user["role"]
        return RedirectResponse("/", status_code=303)
    return layout(request, "Login Failed", '<div class="card"><h2>Login failed</h2><p>Wrong username or password.</p><a href="/login">Try again</a></div>')


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    conn = db()
    residents = conn.execute("SELECT * FROM residents ORDER BY bed").fetchall()
    open_beds = len(BEDS) - len(residents)
    rent_due = conn.execute("SELECT COUNT(*) c FROM rent WHERE status='Due'").fetchone()["c"]
    supply_pending = conn.execute("SELECT COUNT(*) c FROM supplies WHERE status='Pending'").fetchone()["c"]
    overnight_pending = conn.execute("SELECT COUNT(*) c FROM overnights WHERE status='Pending'").fetchone()["c"]

    upcoming = []
    for r in residents:
        label, days_until = next_anniversary_info(r["sobriety_date"])
        if label:
            upcoming.append((days_until, r["name"], label))
    upcoming.sort(key=lambda x: x[0])
    upcoming_rows = "".join([f"<tr><td>{name}</td><td>{label}</td></tr>" for _, name, label in upcoming[:5]]) or "<tr><td colspan='2'>No anniversary dates yet.</td></tr>"

    assigned = {r["bed"]: r["name"] for r in residents}
    bed_cards = [f'<div class="stat"><strong>{bed}</strong><div>{assigned.get(bed, "<span class=\"bed-open\">Open</span>")}</div></div>' for bed in BEDS]

    upcoming_events = conn.execute("SELECT * FROM events WHERE event_date >= ? ORDER BY event_date, event_time LIMIT 5", (date.today().strftime("%Y-%m-%d"),)).fetchall()
    event_rows = "".join([f"<tr><td>{e['event_date']}</td><td>{e['title']}</td><td>{status_badge(e['event_type'])}</td></tr>" for e in upcoming_events]) or "<tr><td colspan='3'>No upcoming events.</td></tr>"

    today_name = date.today().strftime("%A")
    meetings = [m for m in sort_meetings(conn.execute("SELECT * FROM meetings").fetchall()) if m["day"] == today_name]
    meetings_rows = "".join([f"<tr><td>{m['time']}</td><td>{m['title']}</td><td>{m['location'] or ''}</td></tr>" for m in meetings[:5]]) or "<tr><td colspan='3'>No meetings scheduled today.</td></tr>"

    current_week = get_setting(conn, "current_chore_week", "A")
    todays_chores = conn.execute("SELECT * FROM chores WHERE week_type=? AND day=? ORDER BY floor, chore", (current_week, today_name)).fetchall()
    chore_rows = "".join([f"<tr><td>{c['floor']}</td><td>{c['chore']}</td><td>{c['resident'] or '--'}</td><td>{status_badge(c['status'])}</td></tr>" for c in todays_chores[:8]]) or "<tr><td colspan='4'>No chores set for today.</td></tr>"

    body = f"""
    <div class=\"grid\">
        <div class=\"stat\"><div>Residents</div><div class=\"num\">{len(residents)}</div></div>
        <div class=\"stat\"><div>Open Beds</div><div class=\"num\">{open_beds}</div></div>
        <div class=\"stat\"><div>Rent Due</div><div class=\"num\">{rent_due}</div></div>
        <div class=\"stat\"><div>Supply Requests</div><div class=\"num\">{supply_pending}</div></div>
        <div class=\"stat\"><div>Overnight Requests</div><div class=\"num\">{overnight_pending}</div></div>
    </div>
    <div class=\"two-col\">
        <div class=\"card\"><h2>Bed Map</h2><div class=\"grid\">{''.join(bed_cards)}</div></div>
        <div class=\"card\"><h2>Upcoming Anniversaries</h2><table><tr><th>Resident</th><th>When</th></tr>{upcoming_rows}</table></div>
    </div>
    <div class=\"two-col\">
        <div class=\"card\"><h2>Today's Meetings</h2><table><tr><th>Time</th><th>Title</th><th>Location</th></tr>{meetings_rows}</table></div>
        <div class=\"card\"><h2>Upcoming Events</h2><table><tr><th>Date</th><th>Title</th><th>Type</th></tr>{event_rows}</table></div>
    </div>
    <div class=\"card\"><h2>Today's Chores (Week {current_week})</h2><table><tr><th>Floor</th><th>Chore</th><th>Resident</th><th>Status</th></tr>{chore_rows}</table></div>
    """
    conn.close()
    return layout(request, "Dashboard", body)

# Residents
@app.get("/residents", response_class=HTMLResponse)
def residents(request: Request):
    conn = db()
    rows = conn.execute("SELECT * FROM residents ORDER BY bed").fetchall()
    taken = {r["bed"] for r in rows}
    available_beds = [b for b in BEDS if b not in taken]
    add_form = ""
    if is_manager(request):
        bed_options = "".join([f'<option value="{b}">{b}</option>' for b in available_beds]) or '<option value="">No open beds</option>'
        add_form = f"""
        <div class=\"card\"><h2>Add Resident</h2>
            <form method=\"post\" action=\"/addresident\">
                <input name=\"name\" placeholder=\"Name\" required>
                <input name=\"phone\" placeholder=\"Phone\">
                <input name=\"sobriety_date\" type=\"date\">
                <select name=\"bed\" required>{bed_options}</select>
                <button>Add Resident</button>
            </form>
        </div>
        """
    table_rows = ""
    for r in rows:
        actions = ""
        note_cell = r["manager_notes"] if is_manager(request) else ""
        if is_manager(request):
            move_options = "".join([f'<option value="{b}">{b}</option>' for b in BEDS if b == r["bed"] or b not in taken])
            actions = f"""
            <form class=\"inline\" method=\"post\" action=\"/moveresident\"><input type=\"hidden\" name=\"resident_id\" value=\"{r['id']}\"><select name=\"bed\">{move_options}</select><button class=\"alt\">Move</button></form>
            <form class=\"inline\" method=\"post\" action=\"/updateresident\"><input type=\"hidden\" name=\"resident_id\" value=\"{r['id']}\"><input type=\"text\" name=\"name\" value=\"{r['name'] or ''}\"><input type=\"text\" name=\"phone\" value=\"{r['phone'] or ''}\"><input type=\"date\" name=\"sobriety_date\" value=\"{r['sobriety_date'] or ''}\"><input type=\"text\" name=\"manager_notes\" value=\"{r['manager_notes'] or ''}\" placeholder=\"Manager notes\"><button class=\"alt\">Update</button></form>
            <form class=\"inline\" method=\"post\" action=\"/deleteresident\"><input type=\"hidden\" name=\"resident_id\" value=\"{r['id']}\"><button class=\"danger\">Remove</button></form>
            """
        table_rows += f"<tr><td>{r['name']}</td><td>{r['bed']}</td><td>{r['phone'] or ''}</td><td>{r['sobriety_date'] or ''}</td><td>{anniversary_text(r['sobriety_date'])}</td><td>{note_cell}</td><td>{actions}</td></tr>"
    if not table_rows:
        table_rows = "<tr><td colspan='7'>No residents yet.</td></tr>"
    notes_col = "<th>Manager Notes</th>" if is_manager(request) else "<th></th>"
    body = f"{add_form}<div class=\"card\"><h2>Resident List</h2><table><tr><th>Name</th><th>Bed</th><th>Phone</th><th>Sobriety Date</th><th>Time Sober</th>{notes_col}<th>Actions</th></tr>{table_rows}</table></div>"
    conn.close()
    return layout(request, "Residents", body)

@app.post("/addresident")
def addresident(request: Request, name: str = Form(...), bed: str = Form(...), phone: str = Form(""), sobriety_date: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db()
    if not conn.execute("SELECT 1 FROM residents WHERE bed=?", (bed,)).fetchone():
        conn.execute("INSERT INTO residents(name, bed, phone, sobriety_date, manager_notes) VALUES(?,?,?,?,?)", (name, bed, phone, sobriety_date, ""))
        conn.commit()
    conn.close()
    return RedirectResponse("/residents", status_code=303)

@app.post("/updateresident")
def updateresident(request: Request, resident_id: int = Form(...), name: str = Form(...), phone: str = Form(""), sobriety_date: str = Form(""), manager_notes: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE residents SET name=?, phone=?, sobriety_date=?, manager_notes=? WHERE id=?", (name.strip(), phone.strip(), sobriety_date, manager_notes.strip(), resident_id)); conn.commit(); conn.close()
    return RedirectResponse("/residents", status_code=303)

@app.post("/moveresident")
def moveresident(request: Request, resident_id: int = Form(...), bed: str = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db()
    if not conn.execute("SELECT 1 FROM residents WHERE bed=? AND id<>?", (bed, resident_id)).fetchone():
        conn.execute("UPDATE residents SET bed=? WHERE id=?", (bed, resident_id)); conn.commit()
    conn.close(); return RedirectResponse("/residents", status_code=303)

@app.post("/deleteresident")
def deleteresident(request: Request, resident_id: int = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("DELETE FROM residents WHERE id=?", (resident_id,)); conn.commit(); conn.close()
    return RedirectResponse("/residents", status_code=303)

# Meetings
@app.get("/meetings", response_class=HTMLResponse)
def meetings(request: Request):
    conn = db(); rows = sort_meetings(conn.execute("SELECT * FROM meetings").fetchall())
    table_rows = ""
    for r in rows:
        actions = ""
        if is_manager(request):
            actions = f"<form class=\"inline\" method=\"post\" action=\"/updatemeeting\"><input type=\"hidden\" name=\"meeting_id\" value=\"{r['id']}\"><select name=\"day\">{meeting_day_options(r['day'])}</select><input name=\"time\" value=\"{r['time']}\"><input name=\"title\" value=\"{r['title']}\"><input name=\"location\" value=\"{r['location'] or ''}\"><input name=\"chairperson\" value=\"{r['chairperson'] or ''}\"><input name=\"notes\" value=\"{r['notes'] or ''}\"><button class=\"alt\">Update</button></form><form class=\"inline\" method=\"post\" action=\"/deletemeeting\"><input type=\"hidden\" name=\"meeting_id\" value=\"{r['id']}\"><button class=\"danger\">Delete</button></form>"
        table_rows += f"<tr><td>{r['day']}</td><td>{r['time']}</td><td>{r['title']}</td><td>{r['location'] or ''}</td><td>{r['chairperson'] or ''}</td><td>{r['notes'] or ''}</td><td>{actions}</td></tr>"
    if not table_rows: table_rows = '<tr><td colspan="7">No meetings added yet.</td></tr>'
    add_form = ""
    if is_manager(request):
        add_form = f"<div class=\"card\"><h2>Add Meeting Rotation</h2><form method=\"post\" action=\"/addmeeting\"><select name=\"day\" required><option value=\"\">Day</option>{meeting_day_options()}</select><input name=\"time\" placeholder=\"Time (ex: 7:00 PM)\" required><input name=\"title\" placeholder=\"Meeting Title\" required><input name=\"location\" placeholder=\"Location\"><input name=\"chairperson\" placeholder=\"Chair / Lead\"><input name=\"notes\" placeholder=\"Notes\"><button>Add Meeting</button></form></div>"
    body = f"{add_form}<div class=\"card\"><h2>Meeting Rotation</h2><table><tr><th>Day</th><th>Time</th><th>Title</th><th>Location</th><th>Chair / Lead</th><th>Notes</th><th>Actions</th></tr>{table_rows}</table></div>"
    conn.close(); return layout(request, "Meetings", body)

@app.post("/addmeeting")
def addmeeting(request: Request, day: str = Form(...), time: str = Form(...), title: str = Form(...), location: str = Form(""), chairperson: str = Form(""), notes: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("INSERT INTO meetings(day, time, title, location, chairperson, notes) VALUES(?,?,?,?,?,?)", (day, time, title, location, chairperson, notes)); conn.commit(); conn.close(); return RedirectResponse("/meetings", status_code=303)

@app.post("/updatemeeting")
def updatemeeting(request: Request, meeting_id: int = Form(...), day: str = Form(...), time: str = Form(...), title: str = Form(...), location: str = Form(""), chairperson: str = Form(""), notes: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE meetings SET day=?, time=?, title=?, location=?, chairperson=?, notes=? WHERE id=?", (day, time, title, location, chairperson, notes, meeting_id)); conn.commit(); conn.close(); return RedirectResponse("/meetings", status_code=303)

@app.post("/deletemeeting")
def deletemeeting(request: Request, meeting_id: int = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("DELETE FROM meetings WHERE id=?", (meeting_id,)); conn.commit(); conn.close(); return RedirectResponse("/meetings", status_code=303)

# Events
@app.get("/events", response_class=HTMLResponse)
def events(request: Request):
    conn = db()
    residents = conn.execute("SELECT * FROM residents ORDER BY name").fetchall()
    anniversary_rows = []
    for r in residents:
        label, days_until = next_anniversary_info(r["sobriety_date"])
        if label:
            anniversary_rows.append((days_until, r["name"], r["sobriety_date"], label))
    anniversary_rows.sort(key=lambda x: x[0])
    manual_events = conn.execute("SELECT * FROM events ORDER BY event_date, event_time").fetchall()
    add_form = ""
    if is_manager(request):
        add_form = "<div class=\"card\"><h2>Add Event</h2><form method=\"post\" action=\"/addevent\"><input name=\"title\" placeholder=\"Title\" required><select name=\"event_type\" required><option value=\"Meeting\">Meeting</option><option value=\"Group Outing\">Group Outing</option><option value=\"House Event\">House Event</option></select><input type=\"date\" name=\"event_date\" required><input type=\"time\" name=\"event_time\"><textarea name=\"details\" placeholder=\"Details\"></textarea><br><button>Add Event</button></form></div>"
    anniversary_table = "".join([f"<tr><td>{name}</td><td>{sobriety_date}</td><td>{label}</td></tr>" for _, name, sobriety_date, label in anniversary_rows]) or "<tr><td colspan='3'>No anniversary dates entered yet.</td></tr>"
    events_table = ""
    for e in manual_events:
        actions = ""
        if is_manager(request):
            actions = f"<form class=\"inline\" method=\"post\" action=\"/updateevent\"><input type=\"hidden\" name=\"event_id\" value=\"{e['id']}\"><input name=\"title\" value=\"{e['title']}\" required><select name=\"event_type\" required><option value=\"Meeting\" {'selected' if e['event_type']=='Meeting' else ''}>Meeting</option><option value=\"Group Outing\" {'selected' if e['event_type']=='Group Outing' else ''}>Group Outing</option><option value=\"House Event\" {'selected' if e['event_type']=='House Event' else ''}>House Event</option></select><input type=\"date\" name=\"event_date\" value=\"{e['event_date']}\" required><input type=\"time\" name=\"event_time\" value=\"{e['event_time'] or ''}\"><input name=\"details\" value=\"{e['details'] or ''}\"><button class=\"alt\">Update</button></form><form class=\"inline\" method=\"post\" action=\"/deleteevent\"><input type=\"hidden\" name=\"event_id\" value=\"{e['id']}\"><button class=\"danger\">Delete</button></form>"
        events_table += f"<tr><td>{e['event_date']}</td><td>{e['event_time'] or ''}</td><td>{e['title']}</td><td>{status_badge(e['event_type'])}</td><td>{e['details'] or ''}</td><td>{actions}</td></tr>"
    if not events_table: events_table = "<tr><td colspan='6'>No events added yet.</td></tr>"
    body = f"{add_form}<div class=\"card\"><h2>Anniversary Announcements</h2><table><tr><th>Resident</th><th>Sobriety Date</th><th>Announcement</th></tr>{anniversary_table}</table></div><div class=\"card\"><h2>Meetings and Group Outings</h2><table><tr><th>Date</th><th>Time</th><th>Title</th><th>Type</th><th>Details</th><th>Actions</th></tr>{events_table}</table></div>"
    conn.close(); return layout(request, "Events", body)

@app.post("/addevent")
def addevent(request: Request, title: str = Form(...), event_type: str = Form(...), event_date: str = Form(...), event_time: str = Form(""), details: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("INSERT INTO events(title, event_type, event_date, event_time, details) VALUES(?,?,?,?,?)", (title, event_type, event_date, event_time, details)); conn.commit(); conn.close(); return RedirectResponse("/events", status_code=303)

@app.post("/updateevent")
def updateevent(request: Request, event_id: int = Form(...), title: str = Form(...), event_type: str = Form(...), event_date: str = Form(...), event_time: str = Form(""), details: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE events SET title=?, event_type=?, event_date=?, event_time=?, details=? WHERE id=?", (title, event_type, event_date, event_time, details, event_id)); conn.commit(); conn.close(); return RedirectResponse("/events", status_code=303)

@app.post("/deleteevent")
def deleteevent(request: Request, event_id: int = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("DELETE FROM events WHERE id=?", (event_id,)); conn.commit(); conn.close(); return RedirectResponse("/events", status_code=303)


# Chores
@app.get("/chores", response_class=HTMLResponse)
def chores(request: Request):
    conn = db()
    current_week = get_setting(conn, "current_chore_week", "A")
    other_week = "B" if current_week == "A" else "A"
    today_name = date.today().strftime("%A")

    current_sections = build_daily_readonly_sections(conn, current_week)
    other_sections = build_daily_readonly_sections(conn, other_week)

    today_rows = conn.execute(
        "SELECT * FROM chores WHERE week_type=? AND day=? ORDER BY floor, chore",
        (current_week, today_name),
    ).fetchall()

    today_table = "".join([
        f"<tr><td>{r['floor']}</td><td>{r['chore']}</td><td>{r['resident'] or '--'}</td><td>{status_badge(r['status'])}</td></tr>"
        for r in today_rows
    ]) or "<tr><td colspan='4'>No chores set for today.</td></tr>"

    manager_tools = ""
    if can_manage_chores(request):
        weekly_editor = build_weekly_slot_editor(conn, current_week)
        manager_tools = f"""
        <div class="card">
            <div class="week-banner">
                <div>
                    <h2>Weekly Chore Assignments</h2>
                    <div class="small">Assign each chore once for the whole week. Residents still see chores by day below.</div>
                </div>
                <div>
                    <form class="inline" method="post" action="/rollover_week">
                        <button>Switch to Week {other_week}</button>
                    </form>
                    <form class="inline" method="post" action="/copy_week">
                        <input type="hidden" name="source_week" value="{current_week}">
                        <input type="hidden" name="target_week" value="{other_week}">
                        <button class="alt">Copy {current_week} to {other_week}</button>
                    </form>
                    <form class="inline" method="post" action="/clear_week">
                        <input type="hidden" name="week_type" value="{current_week}">
                        <button class="danger">Clear Week {current_week}</button>
                    </form>
                </div>
            </div>
            <form method="post" action="/save_weekly_slots">
                <input type="hidden" name="week_type" value="{current_week}">
                {weekly_editor}
                <button>Save Week Assignments</button>
            </form>
        </div>
        """

    body = f"""
    <div class="card">
        <div class="week-banner">
            <div>
                <h2>Chore Calendar</h2>
                <div class="small">Current rotation week: <strong>{current_week}</strong></div>
            </div>
            <div class="small">Weekly assignment view. Status tracking stays separate from assignment editing.</div>
        </div>
    </div>
    {manager_tools}
    <div class="card"><h2>Today: {today_name} (Week {current_week})</h2><table><tr><th>Floor</th><th>Chore</th><th>Resident</th><th>Status</th></tr>{today_table}</table></div>
    <div class="card"><h2>Week {current_week} Overview</h2><div class="small">This is the live week everyone is using now.</div></div>
    {current_sections}
    <div class="card"><h2>Week {other_week} Preview</h2><div class="small">This lets you check the other rotation without switching away from the current week.</div></div>
    {other_sections}
    """
    conn.close()
    return layout(request, "Chores", body)


@app.post("/save_weekly_slots")
async def save_weekly_slots(request: Request):
    deny = choreboss_required(request)
    if deny:
        return deny
    conn = db()
    form = await request.form()
    week_type = str(form.get("week_type", get_setting(conn, "current_chore_week", "A")))
    get_week_rows(conn, week_type)
    for floor, chore_list in CHORE_LAYOUT.items():
        for chore in chore_list:
            resident = str(form.get(weekly_chore_select_name(floor, chore), "")).strip()
            for day in DAYS:
                conn.execute(
                    "UPDATE chores SET resident=? WHERE week_type=? AND floor=? AND chore=? AND day=?",
                    (resident, week_type, floor, chore, day),
                )
    conn.commit()
    conn.close()
    return RedirectResponse("/chores", status_code=303)


@app.post("/updatechore")
def updatechore(request: Request, chore_id: int = Form(...), resident: str = Form(""), action: str = Form("save")):
    deny = choreboss_required(request)
    if deny:
        return deny
    conn = db()
    row = conn.execute("SELECT * FROM chores WHERE id=?", (chore_id,)).fetchone()
    if row:
        status = row["status"]
        if action == "toggle":
            status = "Pending" if status == "Done" else "Done"
        if action == "save":
            conn.execute("UPDATE chores SET resident=?, status=? WHERE id=?", (resident, status, chore_id))
        else:
            conn.execute("UPDATE chores SET status=? WHERE id=?", (status, chore_id))
        conn.commit()
    conn.close()
    return RedirectResponse("/chores", status_code=303)


@app.post("/copy_week")
def copy_week(request: Request, source_week: str = Form(...), target_week: str = Form(...)):
    deny = choreboss_required(request)
    if deny:
        return deny
    conn = db()
    get_week_rows(conn, source_week)
    get_week_rows(conn, target_week)
    for floor, chore_list in CHORE_LAYOUT.items():
        for chore in chore_list:
            source_row = conn.execute(
                "SELECT resident FROM chores WHERE week_type=? AND floor=? AND chore=? AND day=?",
                (source_week, floor, chore, DAYS[0]),
            ).fetchone()
            resident = source_row["resident"] if source_row else ""
            for day in DAYS:
                conn.execute(
                    "UPDATE chores SET resident=?, status='Pending', note='' WHERE week_type=? AND floor=? AND chore=? AND day=?",
                    (resident, target_week, floor, chore, day),
                )
    conn.commit()
    conn.close()
    return RedirectResponse("/chores", status_code=303)


@app.post("/clear_week")
def clear_week(request: Request, week_type: str = Form(...)):
    deny = choreboss_required(request)
    if deny:
        return deny
    conn = db()
    conn.execute(
        "UPDATE chores SET resident='', status='Pending', note='' WHERE week_type=?",
        (week_type,),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/chores", status_code=303)


@app.post("/rollover_week")
def rollover_week(request: Request):
    deny = choreboss_required(request)
    if deny:
        return deny
    conn = db()
    current_week = get_setting(conn, "current_chore_week", "A")
    next_week = "B" if current_week == "A" else "A"
    set_setting(conn, "current_chore_week", next_week)
    conn.execute("UPDATE chores SET status='Pending' WHERE week_type=?", (next_week,))
    conn.commit()
    conn.close()
    return RedirectResponse("/chores", status_code=303)

# Rent
@app.get("/rent", response_class=HTMLResponse)
def rent(request: Request):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); rows = conn.execute("SELECT * FROM rent ORDER BY id DESC").fetchall()
    actions_top = f'<div class="card"><h2>Generate Weekly Rent</h2><form method="post" action="/genrent"><button>Generate ${RENT_AMOUNT} Rent For All Residents</button></form></div>'
    table_rows = ""
    for r in rows:
        actions = "" if r["status"] == "Paid" else f'<form class="inline" method="post" action="/markpaid"><input type="hidden" name="rent_id" value="{r["id"]}"><button>Mark Paid</button></form>'
        table_rows += f"<tr><td>{r['resident']}</td><td>${r['amount']}</td><td>{status_badge(r['status'])}</td><td>{r['created_at'] or ''}</td><td>{actions}</td></tr>"
    if not table_rows: table_rows = "<tr><td colspan='5'>No rent records yet.</td></tr>"
    body = f"{actions_top}<div class=\"card\"><h2>Rent Ledger</h2><table><tr><th>Resident</th><th>Amount</th><th>Status</th><th>Created</th><th>Actions</th></tr>{table_rows}</table></div>"
    conn.close(); return layout(request, "Rent", body)

@app.post("/genrent")
def genrent(request: Request):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); residents = conn.execute("SELECT * FROM residents ORDER BY name").fetchall(); today = datetime.now().strftime("%Y-%m-%d")
    for r in residents: conn.execute("INSERT INTO rent(resident, amount, status, created_at) VALUES(?,?,?,?)", (r["name"], RENT_AMOUNT, "Due", today))
    conn.commit(); conn.close(); return RedirectResponse("/rent", status_code=303)

@app.post("/markpaid")
def markpaid(request: Request, rent_id: int = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE rent SET status='Paid' WHERE id=?", (rent_id,)); conn.commit(); conn.close(); return RedirectResponse("/rent", status_code=303)

# Supplies, Overnights, Checkin, Drug tests
@app.get("/supplies", response_class=HTMLResponse)
def supplies(request: Request):
    conn = db(); form_html = f'<div class="card"><h2>Request Supply</h2><form method="post" action="/addsupply">{resident_select(conn)}<input name="item" placeholder="Item needed" required><button>Request</button></form></div>'
    rows = conn.execute("SELECT * FROM supplies ORDER BY id DESC").fetchall(); table_rows = ""
    for r in rows:
        actions = ""
        if is_manager(request) and r["status"] == "Pending":
            actions = f'<form class="inline" method="post" action="/updatesupply"><input type="hidden" name="supply_id" value="{r["id"]}"><input type="hidden" name="status" value="Approved"><button>Approve</button></form><form class="inline" method="post" action="/updatesupply"><input type="hidden" name="supply_id" value="{r["id"]}"><input type="hidden" name="status" value="Denied"><button class="danger">Deny</button></form>'
        table_rows += f"<tr><td>{r['resident']}</td><td>{r['item']}</td><td>{status_badge(r['status'])}</td><td>{r['created_at'] or ''}</td><td>{actions}</td></tr>"
    if not table_rows: table_rows = "<tr><td colspan='5'>No supply requests yet.</td></tr>"
    body = f"{form_html}<div class=\"card\"><h2>Supply Requests</h2><table><tr><th>Resident</th><th>Item</th><th>Status</th><th>Created</th><th>Actions</th></tr>{table_rows}</table></div>"
    conn.close(); return layout(request, "Supplies", body)

@app.post("/addsupply")
def addsupply(resident: str = Form(...), item: str = Form(...)):
    conn = db(); conn.execute("INSERT INTO supplies(resident, item, status, created_at) VALUES(?,?,?,?)", (resident, item, "Pending", datetime.now().strftime("%Y-%m-%d"))); conn.commit(); conn.close(); return RedirectResponse("/supplies", status_code=303)

@app.post("/updatesupply")
def updatesupply(request: Request, supply_id: int = Form(...), status: str = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE supplies SET status=? WHERE id=?", (status, supply_id)); conn.commit(); conn.close(); return RedirectResponse("/supplies", status_code=303)

@app.get("/overnights", response_class=HTMLResponse)
def overnights(request: Request):
    conn = db(); form_html = f'<div class="card"><h2>Request Overnight</h2><form method="post" action="/addovernight">{resident_select(conn)}<input name="dateout" placeholder="Date Out (YYYY-MM-DD)" required><input name="datein" placeholder="Return Date (YYYY-MM-DD)" required><button>Request</button></form></div>'
    rows = conn.execute("SELECT * FROM overnights ORDER BY id DESC").fetchall(); table_rows = ""
    for r in rows:
        actions = ""
        if is_manager(request) and r["status"] == "Pending":
            actions = f'<form class="inline" method="post" action="/updateovernight"><input type="hidden" name="overnight_id" value="{r["id"]}"><input type="hidden" name="status" value="Approved"><button>Approve</button></form><form class="inline" method="post" action="/updateovernight"><input type="hidden" name="overnight_id" value="{r["id"]}"><input type="hidden" name="status" value="Denied"><button class="danger">Deny</button></form>'
        table_rows += f"<tr><td>{r['resident']}</td><td>{r['date_out']}</td><td>{r['date_in']}</td><td>{status_badge(r['status'])}</td><td>{r['created_at'] or ''}</td><td>{actions}</td></tr>"
    if not table_rows: table_rows = "<tr><td colspan='6'>No overnight requests yet.</td></tr>"
    body = f"{form_html}<div class=\"card\"><h2>Overnight Requests</h2><table><tr><th>Resident</th><th>Date Out</th><th>Date In</th><th>Status</th><th>Created</th><th>Actions</th></tr>{table_rows}</table></div>"
    conn.close(); return layout(request, "Overnights", body)

@app.post("/addovernight")
def addovernight(resident: str = Form(...), dateout: str = Form(...), datein: str = Form(...)):
    conn = db(); conn.execute("INSERT INTO overnights(resident, date_out, date_in, status, created_at) VALUES(?,?,?,?,?)", (resident, dateout, datein, "Pending", datetime.now().strftime("%Y-%m-%d"))); conn.commit(); conn.close(); return RedirectResponse("/overnights", status_code=303)

@app.post("/updateovernight")
def updateovernight(request: Request, overnight_id: int = Form(...), status: str = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE overnights SET status=? WHERE id=?", (status, overnight_id)); conn.commit(); conn.close(); return RedirectResponse("/overnights", status_code=303)

@app.get("/checkin", response_class=HTMLResponse)
def checkin(request: Request):
    conn = db(); rows = conn.execute("SELECT * FROM checkins ORDER BY id DESC").fetchall()
    log_rows = "".join([f"<tr><td>{r['resident']}</td><td>{status_badge(r['status'])}</td><td>{r['time']}</td><td>{r['note'] or ''}</td></tr>" for r in rows]) or "<tr><td colspan='4'>No check-ins yet.</td></tr>"
    body = f'<div class="card"><h2>Resident Check In / Out</h2><form method="post" action="/checkin_action">{resident_select(conn)}<select name="action" required><option value="IN">Check In</option><option value="OUT">Check Out</option></select><input name="note" placeholder="Note"><button>Submit</button></form></div><div class="card"><h2>Activity Log</h2><table><tr><th>Resident</th><th>Status</th><th>Time</th><th>Note</th></tr>{log_rows}</table></div>'
    conn.close(); return layout(request, "Check In / Out", body)

@app.post("/checkin_action")
def checkin_action(resident: str = Form(...), action: str = Form(...), note: str = Form("")):
    conn = db(); conn.execute("INSERT INTO checkins(resident, status, time, note) VALUES(?,?,?,?)", (resident, action, datetime.now().strftime("%Y-%m-%d %H:%M"), note)); conn.commit(); conn.close(); return RedirectResponse("/checkin", status_code=303)

@app.get("/drugtests", response_class=HTMLResponse)
def drugtests(request: Request):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); rows = conn.execute("SELECT * FROM drugtests ORDER BY id DESC").fetchall()
    log_rows = "".join([f"<tr><td>{r['resident']}</td><td>{status_badge(r['result'])}</td><td>{r['date']}</td><td>{r['notes'] or ''}</td></tr>" for r in rows]) or "<tr><td colspan='4'>No drug tests yet.</td></tr>"
    body = f'<div class="card"><h2>Drug Test Log</h2><form method="post" action="/addtest">{resident_select(conn)}<select name="result" required><option value="">Result</option><option value="Negative">Negative</option><option value="Positive">Positive</option></select><input name="notes" placeholder="Notes"><button>Add</button></form></div><div class="card"><table><tr><th>Resident</th><th>Result</th><th>Date</th><th>Notes</th></tr>{log_rows}</table></div>'
    conn.close(); return layout(request, "Drug Tests", body)

@app.post("/addtest")
def addtest(request: Request, resident: str = Form(...), result: str = Form(...), notes: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("INSERT INTO drugtests(resident, result, notes, date) VALUES(?,?,?,?)", (resident, result, notes, datetime.now().strftime("%Y-%m-%d"))); conn.commit(); conn.close(); return RedirectResponse("/drugtests", status_code=303)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run("houseflow_app:app", host="0.0.0.0", port=port)
