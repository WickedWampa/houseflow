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

LOGO_DATA_URI = "data:image/webp;base64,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"

DB_PATH = os.path.join(os.environ.get("RENDER_DISK_ROOT", "."), "houseflow.db")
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


def chore_select_name(floor: str, chore: str, day: str) -> str:
    return f"resident__{floor}__{chore}__{day}".replace(" ", "_")


def chore_status_name(floor: str, chore: str, day: str) -> str:
    return f"status__{floor}__{chore}__{day}".replace(" ", "_")

def weekly_chore_select_name(floor: str, chore: str) -> str:
    return f"weekly_resident__{floor}__{chore}".replace(" ", "_")


def sort_meetings(rows):
    return sorted(rows, key=lambda r: (DAY_ORDER.get(r["day"], 99), r["time"]))


def meeting_day_options(selected=""):
    return "".join(f'<option value="{d}" {"selected" if d == selected else ""}>{d}</option>' for d in DAYS)



def nav(request: Request):
    current_path = request.url.path if request and request.url else "/"

    def nav_link(href: str, label: str) -> str:
        active = "active" if current_path == href else ""
        return f'<a class="nav-link {active}" href="{href}">{label}</a>'

    if current_role(request):
        right = (
            f'<div class="topbar-actions">'
            f'<span class="role-chip">{current_role(request).title()}: {current_user(request)}</span>'
            f'<a class="logout-link" href="/logout">Logout</a>'
            f'</div>'
        )
    else:
        right = '<div class="topbar-actions"><a class="logout-link" href="/login">Login</a></div>'

    links = [
        nav_link("/", "Dashboard"),
        nav_link("/residents", "Residents"),
        nav_link("/meetings", "Meetings"),
        nav_link("/events", "Events"),
        nav_link("/supplies", "Supplies"),
        nav_link("/overnights", "Overnights"),
        nav_link("/checkin", "Check In / Out"),
        nav_link("/chores", "Chores"),
    ]
    if is_manager(request):
        links.extend([nav_link("/rent", "Rent"), nav_link("/drugtests", "Drug Tests")])

    return f"""
    <header class=\"site-header\">
        <div class=\"brand-wrap\">
            <div class=\"brand-mark\">
                <img src=\"{LOGO_DATA_URI}\" alt=\"New Life Sober Living logo\">
            </div>
            <div class=\"brand-copy\">
                <div class=\"eyebrow\">New Life Sober Living</div>
                <h1>{APP_TITLE}</h1>
                <div class=\"sub\">Structured house management with a branded control center feel.</div>
            </div>
        </div>
        {right}
    </header>
    <nav class=\"nav\">{''.join(links)}</nav>
    """



def layout(request: Request, title: str, body: str):
    return HTMLResponse(f"""
    <html>
    <head>
        <title>{title}</title>
        <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
        <style>
            :root {{
                --bg-main: #080909;
                --bg-surface: #111314;
                --bg-soft: #171a1d;
                --bg-elevated: #1d2125;
                --border: #2a2f34;
                --border-strong: #3a4048;
                --text-main: #f5f7fa;
                --text-dim: #b6bcc6;
                --text-muted: #88909b;
                --accent: #d33631;
                --accent-strong: #ef4444;
                --accent-soft: rgba(211, 54, 49, 0.14);
                --shadow: 0 18px 45px rgba(0, 0, 0, 0.34);
                --radius-lg: 22px;
                --radius-md: 16px;
                --radius-sm: 12px;
            }}

            * {{ box-sizing: border-box; }}
            html, body {{ min-height: 100%; }}
            body {{
                font-family: Inter, Arial, sans-serif;
                background:
                    radial-gradient(circle at top left, rgba(211, 54, 49, 0.12), transparent 28%),
                    radial-gradient(circle at top right, rgba(255, 255, 255, 0.04), transparent 20%),
                    linear-gradient(180deg, #060707 0%, #0b0d0f 100%);
                color: var(--text-main);
                margin: 0;
                padding: 28px;
            }}

            .page-shell {{
                max-width: 1460px;
                margin: 0 auto;
            }}

            h1, h2, h3 {{
                margin: 0;
                letter-spacing: -0.03em;
            }}

            h1 {{
                font-size: clamp(2rem, 3vw, 3rem);
                font-weight: 800;
            }}

            h2 {{
                font-size: clamp(1.2rem, 1.4vw, 1.7rem);
                font-weight: 800;
                margin-bottom: 10px;
            }}

            h3 {{
                font-size: 1rem;
                font-weight: 700;
                margin-bottom: 8px;
            }}

            a {{
                color: inherit;
                text-decoration: none;
            }}

            .site-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 20px;
                padding: 22px 24px;
                margin-bottom: 16px;
                border: 1px solid rgba(255,255,255,0.07);
                border-radius: 28px;
                background:
                    linear-gradient(145deg, rgba(24, 24, 24, 0.96), rgba(15, 17, 19, 0.98)),
                    linear-gradient(90deg, rgba(211, 54, 49, 0.12), transparent);
                box-shadow: var(--shadow);
            }}

            .brand-wrap {{
                display: flex;
                align-items: center;
                gap: 18px;
                min-width: 0;
            }}

            .brand-mark {{
                width: 86px;
                height: 86px;
                border-radius: 50%;
                background: #000;
                border: 2px solid rgba(255,255,255,0.12);
                box-shadow: 0 10px 30px rgba(0,0,0,0.4), 0 0 0 6px rgba(255,255,255,0.02);
                display: grid;
                place-items: center;
                flex: 0 0 auto;
                overflow: hidden;
            }}

            .brand-mark img {{
                width: 100%;
                height: 100%;
                object-fit: cover;
                display: block;
            }}

            .brand-copy {{
                min-width: 0;
            }}

            .eyebrow {{
                text-transform: uppercase;
                letter-spacing: 0.18em;
                font-size: 11px;
                color: var(--text-muted);
                margin-bottom: 8px;
            }}

            .sub {{
                color: var(--text-dim);
                margin-top: 8px;
                font-size: 0.95rem;
            }}

            .topbar-actions {{
                display: flex;
                align-items: center;
                gap: 12px;
                flex-wrap: wrap;
                justify-content: flex-end;
            }}

            .role-chip {{
                padding: 10px 14px;
                border-radius: 999px;
                background: linear-gradient(180deg, rgba(211,54,49,0.28), rgba(211,54,49,0.16));
                border: 1px solid rgba(211,54,49,0.45);
                color: #fff;
                font-weight: 700;
                font-size: 0.88rem;
                box-shadow: 0 10px 26px rgba(211,54,49,0.14);
            }}

            .logout-link {{
                padding: 10px 14px;
                border-radius: 999px;
                border: 1px solid rgba(255,255,255,0.08);
                background: rgba(255,255,255,0.03);
                color: var(--text-main);
                transition: 0.18s ease;
                font-weight: 600;
            }}

            .logout-link:hover {{
                transform: translateY(-1px);
                border-color: rgba(255,255,255,0.18);
                background: rgba(255,255,255,0.06);
            }}

            .nav {{
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
                padding: 10px;
                margin: 0 0 24px 0;
                border-radius: 22px;
                background: rgba(255,255,255,0.03);
                border: 1px solid rgba(255,255,255,0.06);
                box-shadow: var(--shadow);
            }}

            .nav-link {{
                padding: 11px 16px;
                border-radius: 14px;
                color: var(--text-dim);
                font-weight: 700;
                transition: 0.18s ease;
            }}

            .nav-link:hover {{
                background: rgba(255,255,255,0.04);
                color: #fff;
            }}

            .nav-link.active {{
                color: #fff;
                background: linear-gradient(180deg, rgba(211,54,49,0.92), rgba(176,25,25,0.9));
                box-shadow: 0 12px 26px rgba(211,54,49,0.24);
            }}

            .card {{
                background:
                    linear-gradient(180deg, rgba(24, 27, 31, 0.96), rgba(15, 17, 20, 0.98));
                border: 1px solid rgba(255,255,255,0.07);
                border-radius: var(--radius-lg);
                padding: 22px;
                margin-bottom: 18px;
                overflow-x: auto;
                box-shadow: var(--shadow);
            }}

            .grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                gap: 16px;
            }}

            .stat {{
                background:
                    linear-gradient(180deg, rgba(211,54,49,0.14), rgba(255,255,255,0.02)),
                    linear-gradient(180deg, rgba(27,31,35,0.98), rgba(20,22,25,0.98));
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 20px;
                padding: 18px;
                box-shadow: var(--shadow);
            }}

            .num {{
                font-size: 2rem;
                font-weight: 800;
                color: #fff;
                margin-top: 8px;
            }}

            input, button, select, textarea {{
                width: auto;
                background: #0e1012;
                color: var(--text-main);
                border: 1px solid var(--border-strong);
                border-radius: 14px;
                padding: 12px 14px;
                margin: 4px 6px 4px 0;
                transition: 0.18s ease;
            }}

            input::placeholder, textarea::placeholder {{
                color: var(--text-muted);
            }}

            input:focus, select:focus, textarea:focus {{
                outline: none;
                border-color: rgba(211,54,49,0.85);
                box-shadow: 0 0 0 4px rgba(211,54,49,0.12);
            }}

            textarea {{
                min-height: 88px;
                width: 100%;
                max-width: 560px;
                resize: vertical;
            }}

            button {{
                cursor: pointer;
                background: linear-gradient(180deg, var(--accent-strong), #b81c1c);
                color: #fff;
                font-weight: 800;
                border-color: rgba(255,255,255,0.06);
                box-shadow: 0 14px 28px rgba(211,54,49,0.18);
            }}

            button:hover {{
                transform: translateY(-1px);
                filter: brightness(1.04);
            }}

            button.danger {{
                background: linear-gradient(180deg, #b91c1c, #7f1d1d);
                color: white;
            }}

            button.alt {{
                background: linear-gradient(180deg, #353b44, #22272d);
                color: white;
            }}

            table {{
                width: 100%;
                border-collapse: separate;
                border-spacing: 0;
                overflow: hidden;
                border-radius: 18px;
            }}

            th, td {{
                text-align: left;
                padding: 13px 12px;
                border-bottom: 1px solid rgba(255,255,255,0.07);
                vertical-align: top;
            }}

            th {{
                font-size: 0.85rem;
                letter-spacing: 0.03em;
                text-transform: uppercase;
                color: var(--text-dim);
                background: rgba(255,255,255,0.03);
            }}

            tr:hover td {{
                background: rgba(255,255,255,0.015);
            }}

            .pill {{
                display: inline-block;
                padding: 6px 11px;
                border-radius: 999px;
                font-size: 12px;
                font-weight: 800;
                letter-spacing: 0.01em;
                border: 1px solid transparent;
            }}

            .pending {{ background: rgba(202, 138, 4, 0.18); color: #fde68a; border-color: rgba(202,138,4,0.4); }}
            .approved {{ background: rgba(22, 163, 74, 0.18); color: #bbf7d0; border-color: rgba(22,163,74,0.38); }}
            .denied {{ background: rgba(220, 38, 38, 0.18); color: #fecaca; border-color: rgba(220,38,38,0.38); }}
            .due {{ background: rgba(234, 88, 12, 0.18); color: #fdba74; border-color: rgba(234,88,12,0.38); }}
            .paid {{ background: rgba(211,54,49,0.20); color: #ffd0d0; border-color: rgba(211,54,49,0.35); }}
            .muted {{ background: rgba(148, 163, 184, 0.14); color: #cbd5e1; border-color: rgba(148,163,184,0.22); }}
            .info {{ background: rgba(211,54,49,0.20); color: #fff; border-color: rgba(211,54,49,0.35); }}

            .small {{ color: var(--text-dim); font-size: 13px; }}
            .inline {{ display: inline; }}
            .bed-open {{ color: var(--text-muted); font-style: italic; }}
            .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
            .week-banner {{ display:flex; justify-content:space-between; gap:14px; align-items:center; flex-wrap:wrap; margin-bottom:12px; }}
            .done-cell {{ border-left: 4px solid var(--accent-strong); }}
            .login-shell {{
                min-height: calc(100vh - 56px);
                display: grid;
                place-items: center;
            }}
            .login-card {{
                max-width: 520px;
                width: 100%;
                text-align: center;
                padding: 28px;
            }}
            .login-card .brand-mark {{
                margin: 0 auto 18px auto;
                width: 130px;
                height: 130px;
            }}
            .login-card form {{
                display: grid;
                gap: 10px;
                margin-top: 22px;
            }}
            .hero-card {{
                display: flex;
                gap: 18px;
                align-items: center;
                justify-content: space-between;
                flex-wrap: wrap;
                background:
                    linear-gradient(135deg, rgba(211,54,49,0.16), rgba(255,255,255,0.02)),
                    linear-gradient(180deg, rgba(24, 27, 31, 0.96), rgba(15, 17, 20, 0.98));
            }}
            .hero-copy {{
                max-width: 720px;
            }}
            .hero-title {{
                font-size: clamp(1.7rem, 2.5vw, 2.5rem);
                margin-bottom: 10px;
            }}
            .hero-note {{
                color: var(--text-dim);
                line-height: 1.6;
                max-width: 60ch;
            }}
            .hero-logo {{
                width: 120px;
                height: 120px;
                border-radius: 50%;
                overflow: hidden;
                border: 2px solid rgba(255,255,255,0.12);
                box-shadow: 0 14px 30px rgba(0,0,0,0.3);
                background: #000;
            }}
            .hero-logo img {{
                width: 100%;
                height: 100%;
                object-fit: cover;
                display: block;
            }}

            @media (max-width: 980px) {{
                .two-col {{ grid-template-columns: 1fr; }}
                body {{ padding: 14px; }}
                .site-header {{ padding: 18px; }}
                .brand-mark {{ width: 70px; height: 70px; }}
            }}

            @media (max-width: 720px) {{
                .site-header {{
                    align-items: flex-start;
                }}
                .brand-wrap {{
                    align-items: flex-start;
                }}
                .nav {{
                    gap: 8px;
                }}
                .nav-link {{
                    font-size: 0.92rem;
                }}
                th, td {{
                    padding: 11px 10px;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="page-shell">
            {nav(request)}
            {body}
        </div>
    </body>
    </html>
    """)



@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    body = f"""
    <div class=\"login-shell\">
        <div class=\"card login-card\">
            <div class=\"brand-mark\">
                <img src=\"{LOGO_DATA_URI}\" alt=\"New Life Sober Living logo\">
            </div>
            <div class=\"eyebrow\">HouseFlow access</div>
            <h2>Welcome back</h2>
            <p class=\"small\">Sign in to manage residents, chores, meetings, and house operations in the New Life dashboard.</p>
            <form method=\"post\" action=\"/login\">
                <input name=\"username\" placeholder=\"Username\" required>
                <input name=\"password\" type=\"password\" placeholder=\"Password\" required>
                <button>Login</button>
            </form>
        </div>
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
    <div class=\"card hero-card\"><div class=\"hero-copy\"><div class=\"eyebrow\">Branded dashboard</div><div class=\"hero-title\">Run {HOUSE_NAME} with a cleaner black, white, and red control center.</div><div class=\"hero-note\">Track residents, keep weekly chores moving, review requests, and manage day-to-day house operations from one place.</div></div><div class=\"hero-logo\"><img src=\"{LOGO_DATA_URI}\" alt=\"New Life Sober Living logo\"></div></div>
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
def build_weekly_chore_table(conn, request: Request, week_type: str, editable: bool = False):
    lookup = get_week_rows(conn, week_type)
    sections = []
    for floor, chore_list in CHORE_LAYOUT.items():
        body_rows = ""
        for chore in chore_list:
            day_cells = ""
            for day in DAYS:
                r = lookup[(floor, chore, day)]
                resident_name = r["resident"] or "--"
                status = r["status"] or "Pending"
                cell_class = "done-cell" if status == "Done" else ""
                if editable:
                    resident_field = chore_select_name(floor, chore, day)
                    status_field = chore_status_name(floor, chore, day)
                    pending_sel = "selected" if status == "Pending" else ""
                    done_sel = "selected" if status == "Done" else ""
                    day_cells += (
                        f'<td class="{cell_class}">'
                        f'<select name="{resident_field}">{resident_options(conn, r["resident"] or "")}</select>'
                        f'<select name="{status_field}">'
                        f'<option value="Pending" {pending_sel}>Pending</option>'
                        f'<option value="Done" {done_sel}>Done</option>'
                        f'</select></td>'
                    )
                elif can_manage_chores(request):
                    day_cells += f"<td class=\"{cell_class}\"><form method=\"post\" action=\"/updatechore\"><input type=\"hidden\" name=\"chore_id\" value=\"{r['id']}\"><select name=\"resident\">{resident_options(conn, r['resident'] or '')}</select><div>{status_badge(status)}</div><button name=\"action\" value=\"save\" class=\"alt\">Save</button><button name=\"action\" value=\"toggle\">{'Undo' if status == 'Done' else 'Done'}</button></form></td>"
                else:
                    day_cells += f"<td class=\"{cell_class}\"><div><strong>{resident_name}</strong></div><div>{status_badge(status)}</div></td>"
            body_rows += f"<tr><td><strong>{chore}</strong></td>{day_cells}</tr>"
        sections.append(f"<div class=\"card\"><h2>{floor}</h2><table><tr><th>Chore</th>{''.join(f'<th>{d[:3]}</th>' for d in DAYS)}</tr>{body_rows}</table></div>")
    return "".join(sections)


@app.get("/chores", response_class=HTMLResponse)
def chores(request: Request):
    conn = db()
    current_week = get_setting(conn, "current_chore_week", "A")
    current_sections = build_weekly_chore_table(conn, request, current_week, editable=False)
    other_week = "B" if current_week == "A" else "A"
    other_sections = build_weekly_chore_table(conn, request, other_week, editable=False)
    today_name = date.today().strftime("%A")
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
        weekly_editor = build_weekly_chore_table(conn, request, current_week, editable=True)
        manager_tools = f'''        <div class="card">
            <div class="week-banner">
                <div>
                    <h2>Chore Boss Panel</h2>
                    <div class="small">Bulk edit the whole active week in one shot. This is the fast weekly editor.</div>
                </div>
                <div>
                    <form class="inline" method="post" action="/rollover_week"><button>Switch to Week {other_week}</button></form>
                    <form class="inline" method="post" action="/copy_week"><input type="hidden" name="source_week" value="{current_week}"><input type="hidden" name="target_week" value="{other_week}"><button class="alt">Copy {current_week} to {other_week}</button></form>
                    <form class="inline" method="post" action="/clear_week"><input type="hidden" name="week_type" value="{current_week}"><button class="danger">Clear Week {current_week}</button></form>
                </div>
            </div>
            <form method="post" action="/save_weekly_chores">
                <input type="hidden" name="week_type" value="{current_week}">
                {weekly_editor}
                <button>Save Full Week {current_week}</button>
            </form>
        </div>
        '''

    body = f'''    <div class="card">
        <div class="week-banner">
            <div>
                <h2>Chore Calendar</h2>
                <div class="small">Current rotation week: <strong>{current_week}</strong></div>
            </div>
            <div class="small">One resident per chore. Done marks stay with each cell.</div>
        </div>
    </div>
    {manager_tools}
    <div class="card"><h2>Today: {today_name} (Week {current_week})</h2><table><tr><th>Floor</th><th>Chore</th><th>Resident</th><th>Status</th></tr>{today_table}</table></div>
    <div class="card"><h2>Week {current_week} Overview</h2><div class="small">This is the live week everyone is using now.</div></div>
    {current_sections}
    <div class="card"><h2>Week {other_week} Preview</h2><div class="small">This lets you check the other rotation without switching away from the current week.</div></div>
    {other_sections}
    '''
    conn.close()
    return layout(request, "Chores", body)



@app.post("/save_weekly_chores")
async def save_weekly_chores(request: Request):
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
    if deny: return deny
    conn = db(); row = conn.execute("SELECT * FROM chores WHERE id=?", (chore_id,)).fetchone()
    if row:
        status = row["status"]
        if action == "toggle":
            status = "Pending" if status == "Done" else "Done"
        conn.execute("UPDATE chores SET resident=?, status=? WHERE id=?", (resident, status, chore_id)); conn.commit()
    conn.close(); return RedirectResponse("/chores", status_code=303)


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
            for day in DAYS:
                src = conn.execute(
                    "SELECT resident, status, note FROM chores WHERE week_type=? AND floor=? AND chore=? AND day=?",
                    (source_week, floor, chore, day),
                ).fetchone()
                conn.execute(
                    "UPDATE chores SET resident=?, status='Pending', note=? WHERE week_type=? AND floor=? AND chore=? AND day=?",
                    (src["resident"] if src else "", src["note"] if src else "", target_week, floor, chore, day),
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
    if deny: return deny
    conn = db(); current_week = get_setting(conn, "current_chore_week", "A"); next_week = "B" if current_week == "A" else "A"; set_setting(conn, "current_chore_week", next_week); conn.execute("UPDATE chores SET status='Pending' WHERE week_type=?", (next_week,)); conn.commit(); conn.close(); return RedirectResponse("/chores", status_code=303)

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
