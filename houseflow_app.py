from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
import sqlite3
from datetime import datetime, date
import os
import hashlib
import secrets
import uvicorn

APP_TITLE = "HouseFlow"
HOUSE_NAME = "New Life Sober Living"
RENT_AMOUNT = 200
DB_PATH = os.path.join(os.environ.get("RENDER_DISK_ROOT", "."), "houseflow.db")
SESSION_SECRET = os.environ.get("SESSION_SECRET", "change-this-now")
DEFAULT_MANAGER_USERNAME = os.environ.get("MANAGER_USERNAME", "manager")
DEFAULT_MANAGER_PASSWORD = os.environ.get("MANAGER_PASSWORD", "houseflow123")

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
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200000).hex()
    return f"{salt}${hashed}"


def verify_password(password: str, password_hash: str) -> bool:
    if not password_hash or "$" not in password_hash:
        return False
    salt, saved_hash = password_hash.split("$", 1)
    test_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200000).hex()
    return secrets.compare_digest(saved_hash, test_hash)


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

    user = conn.execute("SELECT * FROM users WHERE username=?", (DEFAULT_MANAGER_USERNAME,)).fetchone()
    if not user:
        conn.execute(
            "INSERT INTO users(username,password,password_hash,role) VALUES(?,?,?,?)",
            (DEFAULT_MANAGER_USERNAME, None, hash_password(DEFAULT_MANAGER_PASSWORD), "manager")
        )
    elif not user["password_hash"]:
        conn.execute("UPDATE users SET password_hash=? WHERE username=?", (hash_password(DEFAULT_MANAGER_PASSWORD), DEFAULT_MANAGER_USERNAME))

    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init()


def is_manager(request: Request) -> bool:
    return request.session.get("role") == "manager"


def current_user(request: Request) -> str:
    return request.session.get("username", "")


def manager_required(request: Request):
    if not is_manager(request):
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
        "pending": "pending", "approved": "approved", "denied": "denied",
        "due": "due", "paid": "paid", "negative": "approved",
        "positive": "denied", "in": "approved", "out": "due",
        "meeting": "info", "group outing": "paid", "anniversary": "approved",
        "house event": "muted"
    }.get(s, "muted")
    return f'<span class="pill {css}">{status}</span>'


def resident_select(conn, name="resident", selected=""):
    residents = conn.execute("SELECT name FROM residents ORDER BY name").fetchall()
    options = ['<option value="">Select resident</option>']
    for r in residents:
        sel = " selected" if r["name"] == selected else ""
        options.append(f'<option value="{r["name"]}"{sel}>{r["name"]}</option>')
    return f'<select name="{name}" required>{"".join(options)}</select>'


def sort_meetings(rows):
    return sorted(rows, key=lambda r: (DAY_ORDER.get(r["day"], 99), r["time"]))


def meeting_day_options(selected=""):
    days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    return "".join(f'<option value="{d}" {"selected" if d == selected else ""}>{d}</option>' for d in days)


def nav(request: Request):
    right = f'<span class="pill info">Manager: {current_user(request)}</span> <a href="/logout">Logout</a>' if is_manager(request) else '<a href="/login">Manager Login</a>'
    return f"""
    <div class="topbar"><div><h1>{APP_TITLE}</h1><div class="sub">{HOUSE_NAME}</div></div><div>{right}</div></div>
    <div class="nav">
        <a href="/">Dashboard</a>
        <a href="/residents">Residents</a>
        <a href="/meetings">Meetings</a>
        <a href="/events">Events</a>
        <a href="/rent">Rent</a>
        <a href="/supplies">Supplies</a>
        <a href="/overnights">Overnights</a>
        <a href="/checkin">Check In / Out</a>
        <a href="/drugtests">Drug Tests</a>
    </div>
    """


def layout(request: Request, title: str, body: str):
    return HTMLResponse(f"""
    <html><head><title>{title}</title><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
    body{{font-family:Arial,sans-serif;background:#0f172a;color:white;margin:0;padding:24px}}
    h1,h2,h3{{margin-top:0}} a{{color:#67e8f9;text-decoration:none}}
    .topbar{{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}}
    .sub{{color:#94a3b8;margin-top:2px}} .nav{{display:flex;gap:12px;flex-wrap:wrap;padding:12px 0 18px;border-bottom:1px solid #334155;margin-bottom:22px}}
    .card{{background:#111827;border:1px solid #334155;border-radius:14px;padding:18px;margin-bottom:18px}}
    .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}}
    .stat{{background:#1e293b;border:1px solid #334155;border-radius:14px;padding:16px}}
    .num{{font-size:28px;font-weight:bold;color:#67e8f9;margin-top:6px}}
    input,button,select,textarea{{background:#0f172a;color:white;border:1px solid #475569;border-radius:10px;padding:10px;margin:4px 4px 4px 0}}
    textarea{{min-height:70px;width:100%;max-width:500px}} button{{cursor:pointer;background:#06b6d4;color:#082f49;font-weight:bold}}
    button.danger{{background:#dc2626;color:white}} button.alt{{background:#334155;color:white}}
    table{{width:100%;border-collapse:collapse}} th,td{{text-align:left;padding:10px;border-bottom:1px solid #334155;vertical-align:top}}
    .pill{{display:inline-block;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:bold}}
    .pending{{background:#78350f;color:#fde68a}} .approved{{background:#14532d;color:#bbf7d0}} .denied{{background:#7f1d1d;color:#fecaca}}
    .due{{background:#7c2d12;color:#fed7aa}} .paid{{background:#164e63;color:#a5f3fc}} .muted{{background:#334155;color:#cbd5e1}} .info{{background:#1d4ed8;color:white}}
    .small{{color:#94a3b8;font-size:13px}} .inline{{display:inline}} .bed-open{{color:#94a3b8}}
    .two-col{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
    @media (max-width:900px){{.two-col{{grid-template-columns:1fr}} body{{padding:14px}}}}
    </style></head><body>{nav(request)}{body}</body></html>
    """)

# Auth
@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return layout(request, "Login", '<div class="card"><h2>Manager Login</h2><form method="post" action="/login"><input name="username" placeholder="Username" required><input name="password" type="password" placeholder="Password" required><button>Login</button></form><p class="small">Ask an admin for the manager password.</p></div>')

@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = db(); user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone(); conn.close()
    if user and verify_password(password, user["password_hash"]):
        request.session["username"] = user["username"]; request.session["role"] = user["role"]
        return RedirectResponse("/", status_code=303)
    return layout(request, "Login Failed", '<div class="card"><h2>Login failed</h2><p>Wrong username or password.</p><a href="/login">Try again</a></div>')

@app.get("/logout")
def logout(request: Request):
    request.session.clear(); return RedirectResponse("/", status_code=303)

# Dashboard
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
        if label: upcoming.append((days_until, r["name"], label))
    upcoming.sort(key=lambda x: x[0])
    upcoming_rows = "".join([f"<tr><td>{name}</td><td>{label}</td></tr>" for _, name, label in upcoming[:5]]) or "<tr><td colspan='2'>No anniversary dates yet.</td></tr>"
    assigned = {r["bed"]: r["name"] for r in residents}
    bed_cards = [f'<div class="stat"><strong>{bed}</strong><div>{assigned.get(bed,"Open") if bed in assigned else "Open"}</div></div>' if bed in assigned else f'<div class="stat"><strong>{bed}</strong><div class="bed-open">Open</div></div>' for bed in BEDS]
    upcoming_events = conn.execute("SELECT * FROM events WHERE event_date >= ? ORDER BY event_date, event_time LIMIT 5", (date.today().strftime("%Y-%m-%d"),)).fetchall()
    event_rows = "".join([f"<tr><td>{e['event_date']}</td><td>{e['title']}</td><td>{status_badge(e['event_type'])}</td></tr>" for e in upcoming_events]) or "<tr><td colspan='3'>No upcoming events.</td></tr>"
    todays_meetings = [m for m in sort_meetings(conn.execute("SELECT * FROM meetings").fetchall()) if m["day"] == date.today().strftime("%A")]
    meetings_rows = "".join([f"<tr><td>{m['time']}</td><td>{m['title']}</td><td>{m['location'] or ''}</td></tr>" for m in todays_meetings[:5]]) or "<tr><td colspan='3'>No meetings scheduled today.</td></tr>"
    body = f"""
    <div class="grid"><div class="stat"><div>Residents</div><div class="num">{len(residents)}</div></div><div class="stat"><div>Open Beds</div><div class="num">{open_beds}</div></div><div class="stat"><div>Rent Due</div><div class="num">{rent_due}</div></div><div class="stat"><div>Supply Requests</div><div class="num">{supply_pending}</div></div><div class="stat"><div>Overnight Requests</div><div class="num">{overnight_pending}</div></div></div>
    <div class="two-col"><div class="card"><h2>Bed Map</h2><div class="grid">{''.join(bed_cards)}</div></div><div class="card"><h2>Upcoming Anniversaries</h2><table><tr><th>Resident</th><th>When</th></tr>{upcoming_rows}</table></div></div>
    <div class="two-col"><div class="card"><h2>Today's Meetings</h2><table><tr><th>Time</th><th>Title</th><th>Location</th></tr>{meetings_rows}</table></div><div class="card"><h2>Upcoming Events</h2><table><tr><th>Date</th><th>Title</th><th>Type</th></tr>{event_rows}</table></div></div>
    """
    conn.close(); return layout(request, "Dashboard", body)

# Residents
@app.get("/residents", response_class=HTMLResponse)
def residents(request: Request):
    conn = db(); rows = conn.execute("SELECT * FROM residents ORDER BY bed").fetchall(); taken = {r["bed"] for r in rows}; available_beds = [b for b in BEDS if b not in taken]
    if is_manager(request):
        bed_options = "".join([f'<option value="{b}">{b}</option>' for b in available_beds]) or '<option value="">No open beds</option>'
        add_form = f'<div class="card"><h2>Add Resident</h2><form method="post" action="/addresident"><input name="name" placeholder="Name" required><input name="phone" placeholder="Phone"><input name="sobriety_date" type="date"><select name="bed" required>{bed_options}</select><button>Add Resident</button></form></div>'
    else:
        add_form = '<div class="card"><h2>Residents</h2><p class="small">Manager login required to add, update, remove, move, or edit residents.</p></div>'
    table_rows = ""
    for r in rows:
        actions = ""
        if is_manager(request):
            move_options = "".join([f'<option value="{b}">{b}</option>' for b in BEDS if b == r["bed"] or b not in taken])
            actions = f'''<form class="inline" method="post" action="/moveresident"><input type="hidden" name="resident_id" value="{r['id']}"><select name="bed">{move_options}</select><button class="alt">Move</button></form>
            <form class="inline" method="post" action="/updateresident"><input type="hidden" name="resident_id" value="{r['id']}"><input type="text" name="name" value="{r['name'] or ''}" placeholder="Name"><input type="text" name="phone" value="{r['phone'] or ''}" placeholder="Phone"><input type="date" name="sobriety_date" value="{r['sobriety_date'] or ''}"><input type="text" name="manager_notes" value="{r['manager_notes'] or ''}" placeholder="Manager notes"><button class="alt">Update</button></form>
            <form class="inline" method="post" action="/deleteresident"><input type="hidden" name="resident_id" value="{r['id']}"><button class="danger">Remove</button></form>'''
        table_rows += f"<tr><td>{r['name']}</td><td>{r['bed']}</td><td>{r['phone'] or ''}</td><td>{r['sobriety_date'] or ''}</td><td>{anniversary_text(r['sobriety_date'])}</td><td>{r['manager_notes'] or ''}</td><td>{actions}</td></tr>"
    table_rows = table_rows or "<tr><td colspan='7'>No residents yet.</td></tr>"
    body = f'{add_form}<div class="card"><h2>Resident List</h2><table><tr><th>Name</th><th>Bed</th><th>Phone</th><th>Sobriety Date</th><th>Time Sober</th><th>Manager Notes</th><th>Actions</th></tr>{table_rows}</table></div>'
    conn.close(); return layout(request, "Residents", body)

@app.post("/addresident")
def addresident(request: Request, name: str = Form(...), bed: str = Form(...), phone: str = Form(""), sobriety_date: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); existing = conn.execute("SELECT * FROM residents WHERE bed=?", (bed,)).fetchone()
    if existing:
        conn.close(); return layout(request, "Residents", f'<div class="card"><h2>Bed already taken</h2><p>{bed} is already assigned to {existing["name"]}.</p><a href="/residents">Back</a></div>')
    conn.execute("INSERT INTO residents(name, bed, phone, sobriety_date, manager_notes) VALUES(?,?,?,?,?)", (name, bed, phone, sobriety_date, "")); conn.commit(); conn.close()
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
    conn = db(); occupant = conn.execute("SELECT * FROM residents WHERE bed=? AND id<>?", (bed, resident_id)).fetchone()
    if occupant:
        conn.close(); return layout(request, "Residents", f'<div class="card"><h2>Move failed</h2><p>{bed} is already assigned to {occupant["name"]}.</p><a href="/residents">Back</a></div>')
    conn.execute("UPDATE residents SET bed=? WHERE id=?", (bed, resident_id)); conn.commit(); conn.close()
    return RedirectResponse("/residents", status_code=303)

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
            actions = f'''<form class="inline" method="post" action="/updatemeeting"><input type="hidden" name="meeting_id" value="{r['id']}"><select name="day" required>{meeting_day_options(r['day'])}</select><input name="time" value="{r['time']}" required><input name="title" value="{r['title']}" required><input name="location" value="{r['location'] or ''}" placeholder="Location"><input name="chairperson" value="{r['chairperson'] or ''}" placeholder="Chair / Lead"><input name="notes" value="{r['notes'] or ''}" placeholder="Notes"><button class="alt">Update</button></form>
            <form method="post" action="/deletemeeting" style="display:inline;"><input type="hidden" name="meeting_id" value="{r['id']}"><button class="danger">Delete</button></form>'''
        table_rows += f"<tr><td>{r['day']}</td><td>{r['time']}</td><td>{r['title']}</td><td>{r['location'] or ''}</td><td>{r['chairperson'] or ''}</td><td>{r['notes'] or ''}</td><td>{actions}</td></tr>"
    table_rows = table_rows or '<tr><td colspan="7">No meetings added yet.</td></tr>'
    add_form = f'<div class="card"><h2>Add Meeting Rotation</h2><form method="post" action="/addmeeting"><select name="day" required><option value="">Day</option>{meeting_day_options()}</select><input name="time" placeholder="Time (ex: 7:00 PM)" required><input name="title" placeholder="Meeting Title" required><input name="location" placeholder="Location"><input name="chairperson" placeholder="Chair / Lead"><input name="notes" placeholder="Notes"><button>Add Meeting</button></form></div>' if is_manager(request) else ''
    body = f'{add_form}<div class="card"><h2>Meeting Rotation</h2><table><tr><th>Day</th><th>Time</th><th>Title</th><th>Location</th><th>Chair / Lead</th><th>Notes</th><th>Actions</th></tr>{table_rows}</table></div>'
    conn.close(); return layout(request, "Meetings", body)

@app.post("/addmeeting")
def addmeeting(request: Request, day: str = Form(...), time: str = Form(...), title: str = Form(...), location: str = Form(""), chairperson: str = Form(""), notes: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("INSERT INTO meetings(day, time, title, location, chairperson, notes) VALUES (?, ?, ?, ?, ?, ?)", (day, time, title, location, chairperson, notes)); conn.commit(); conn.close()
    return RedirectResponse("/meetings", status_code=303)

@app.post("/updatemeeting")
def updatemeeting(request: Request, meeting_id: int = Form(...), day: str = Form(...), time: str = Form(...), title: str = Form(...), location: str = Form(""), chairperson: str = Form(""), notes: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE meetings SET day=?, time=?, title=?, location=?, chairperson=?, notes=? WHERE id=?", (day, time, title, location, chairperson, notes, meeting_id)); conn.commit(); conn.close()
    return RedirectResponse("/meetings", status_code=303)

@app.post("/deletemeeting")
def deletemeeting(request: Request, meeting_id: int = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("DELETE FROM meetings WHERE id=?", (meeting_id,)); conn.commit(); conn.close()
    return RedirectResponse("/meetings", status_code=303)

# Events
@app.get("/events", response_class=HTMLResponse)
def events(request: Request):
    conn = db(); residents = conn.execute("SELECT * FROM residents ORDER BY name").fetchall(); anniversary_rows = []
    for r in residents:
        label, days_until = next_anniversary_info(r["sobriety_date"])
        if label: anniversary_rows.append((days_until, r["name"], r["sobriety_date"], label))
    anniversary_rows.sort(key=lambda x: x[0])
    manual_events = conn.execute("SELECT * FROM events ORDER BY event_date, event_time").fetchall()
    add_form = ''
    if is_manager(request):
        add_form = '<div class="card"><h2>Add Event</h2><form method="post" action="/addevent"><input name="title" placeholder="Title" required><select name="event_type" required><option value="Meeting">Meeting</option><option value="Group Outing">Group Outing</option><option value="House Event">House Event</option></select><input type="date" name="event_date" required><input type="time" name="event_time"><textarea name="details" placeholder="Details"></textarea><br><button>Add Event</button></form></div>'
    anniversary_table = "".join([f"<tr><td>{name}</td><td>{sobriety_date}</td><td>{label}</td></tr>" for _, name, sobriety_date, label in anniversary_rows]) or "<tr><td colspan='3'>No anniversary dates entered yet.</td></tr>"
    events_table = ""
    for e in manual_events:
        actions = ""
        if is_manager(request):
            actions = f'''<form class="inline" method="post" action="/updateevent"><input type="hidden" name="event_id" value="{e['id']}"><input name="title" value="{e['title']}" required><select name="event_type" required><option value="Meeting" {"selected" if e['event_type']=="Meeting" else ""}>Meeting</option><option value="Group Outing" {"selected" if e['event_type']=="Group Outing" else ""}>Group Outing</option><option value="House Event" {"selected" if e['event_type']=="House Event" else ""}>House Event</option></select><input type="date" name="event_date" value="{e['event_date']}" required><input type="time" name="event_time" value="{e['event_time'] or ''}"><input name="details" value="{e['details'] or ''}" placeholder="Details"><button class="alt">Update</button></form>
            <form class="inline" method="post" action="/deleteevent"><input type="hidden" name="event_id" value="{e['id']}"><button class="danger">Delete</button></form>'''
        events_table += f"<tr><td>{e['event_date']}</td><td>{e['event_time'] or ''}</td><td>{e['title']}</td><td>{status_badge(e['event_type'])}</td><td>{e['details'] or ''}</td><td>{actions}</td></tr>"
    events_table = events_table or "<tr><td colspan='6'>No events added yet.</td></tr>"
    body = f'{add_form}<div class="card"><h2>Anniversary Announcements</h2><table><tr><th>Resident</th><th>Sobriety Date</th><th>Announcement</th></tr>{anniversary_table}</table></div><div class="card"><h2>Meetings and Group Outings</h2><table><tr><th>Date</th><th>Time</th><th>Title</th><th>Type</th><th>Details</th><th>Actions</th></tr>{events_table}</table></div>'
    conn.close(); return layout(request, "Events", body)

@app.post("/addevent")
def addevent(request: Request, title: str = Form(...), event_type: str = Form(...), event_date: str = Form(...), event_time: str = Form(""), details: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("INSERT INTO events(title, event_type, event_date, event_time, details) VALUES(?,?,?,?,?)", (title, event_type, event_date, event_time, details)); conn.commit(); conn.close()
    return RedirectResponse("/events", status_code=303)

@app.post("/updateevent")
def updateevent(request: Request, event_id: int = Form(...), title: str = Form(...), event_type: str = Form(...), event_date: str = Form(...), event_time: str = Form(""), details: str = Form("")):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE events SET title=?, event_type=?, event_date=?, event_time=?, details=? WHERE id=?", (title, event_type, event_date, event_time, details, event_id)); conn.commit(); conn.close()
    return RedirectResponse("/events", status_code=303)

@app.post("/deleteevent")
def deleteevent(request: Request, event_id: int = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("DELETE FROM events WHERE id=?", (event_id,)); conn.commit(); conn.close()
    return RedirectResponse("/events", status_code=303)

# Rent / supplies / overnights / checkin / drugtests
@app.get("/rent", response_class=HTMLResponse)
def rent(request: Request):
    conn = db(); rows = conn.execute("SELECT * FROM rent ORDER BY id DESC").fetchall()
    actions_top = f'<div class="card"><h2>Generate Weekly Rent</h2><form method="post" action="/genrent"><button>Generate ${RENT_AMOUNT} Rent For All Residents</button></form></div>' if is_manager(request) else ''
    table_rows = ""
    for r in rows:
        actions = f'<form class="inline" method="post" action="/markpaid"><input type="hidden" name="rent_id" value="{r["id"]}"><button>Mark Paid</button></form>' if is_manager(request) and r["status"] != "Paid" else ''
        table_rows += f"<tr><td>{r['resident']}</td><td>${r['amount']}</td><td>{status_badge(r['status'])}</td><td>{r['created_at'] or ''}</td><td>{actions}</td></tr>"
    table_rows = table_rows or "<tr><td colspan='5'>No rent records yet.</td></tr>"
    conn.close(); return layout(request, "Rent", f'{actions_top}<div class="card"><h2>Rent Ledger</h2><table><tr><th>Resident</th><th>Amount</th><th>Status</th><th>Created</th><th>Actions</th></tr>{table_rows}</table></div>')

@app.post("/genrent")
def genrent(request: Request):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); residents = conn.execute("SELECT * FROM residents ORDER BY name").fetchall(); today = datetime.now().strftime("%Y-%m-%d")
    for r in residents:
        conn.execute("INSERT INTO rent(resident, amount, status, created_at) VALUES(?,?,?,?)", (r["name"], RENT_AMOUNT, "Due", today))
    conn.commit(); conn.close(); return RedirectResponse("/rent", status_code=303)

@app.post("/markpaid")
def markpaid(request: Request, rent_id: int = Form(...)):
    deny = manager_required(request)
    if deny: return deny
    conn = db(); conn.execute("UPDATE rent SET status='Paid' WHERE id=?", (rent_id,)); conn.commit(); conn.close(); return RedirectResponse("/rent", status_code=303)

@app.get("/supplies", response_class=HTMLResponse)
def supplies(request: Request):
    conn = db(); form_html = f'<div class="card"><h2>Request Supply</h2><form method="post" action="/addsupply">{resident_select(conn)}<input name="item" placeholder="Item needed" required><button>Request</button></form></div>'
    rows = conn.execute("SELECT * FROM supplies ORDER BY id DESC").fetchall(); table_rows = ""
    for r in rows:
        actions = ''
        if is_manager(request) and r["status"] == "Pending":
            actions = f'<form class="inline" method="post" action="/updatesupply"><input type="hidden" name="supply_id" value="{r["id"]}"><input type="hidden" name="status" value="Approved"><button>Approve</button></form><form class="inline" method="post" action="/updatesupply"><input type="hidden" name="supply_id" value="{r["id"]}"><input type="hidden" name="status" value="Denied"><button class="danger">Deny</button></form>'
        table_rows += f"<tr><td>{r['resident']}</td><td>{r['item']}</td><td>{status_badge(r['status'])}</td><td>{r['created_at'] or ''}</td><td>{actions}</td></tr>"
    table_rows = table_rows or "<tr><td colspan='5'>No supply requests yet.</td></tr>"
    conn.close(); return layout(request, "Supplies", f'{form_html}<div class="card"><h2>Supply Requests</h2><table><tr><th>Resident</th><th>Item</th><th>Status</th><th>Created</th><th>Actions</th></tr>{table_rows}</table></div>')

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
        actions = ''
        if is_manager(request) and r["status"] == "Pending":
            actions = f'<form class="inline" method="post" action="/updateovernight"><input type="hidden" name="overnight_id" value="{r["id"]}"><input type="hidden" name="status" value="Approved"><button>Approve</button></form><form class="inline" method="post" action="/updateovernight"><input type="hidden" name="overnight_id" value="{r["id"]}"><input type="hidden" name="status" value="Denied"><button class="danger">Deny</button></form>'
        table_rows += f"<tr><td>{r['resident']}</td><td>{r['date_out']}</td><td>{r['date_in']}</td><td>{status_badge(r['status'])}</td><td>{r['created_at'] or ''}</td><td>{actions}</td></tr>"
    table_rows = table_rows or "<tr><td colspan='6'>No overnight requests yet.</td></tr>"
    conn.close(); return layout(request, "Overnights", f'{form_html}<div class="card"><h2>Overnight Requests</h2><table><tr><th>Resident</th><th>Date Out</th><th>Date In</th><th>Status</th><th>Created</th><th>Actions</th></tr>{table_rows}</table></div>')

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
    conn = db(); rows = conn.execute("SELECT * FROM checkins ORDER BY id DESC").fetchall(); log_rows = "".join([f"<tr><td>{r['resident']}</td><td>{status_badge(r['status'])}</td><td>{r['time']}</td><td>{r['note'] or ''}</td></tr>" for r in rows]) or "<tr><td colspan='4'>No check-ins yet.</td></tr>"
    body = f'<div class="card"><h2>Resident Check In / Out</h2><form method="post" action="/checkin_action">{resident_select(conn)}<select name="action" required><option value="IN">Check In</option><option value="OUT">Check Out</option></select><input name="note" placeholder="Note"><button>Submit</button></form></div><div class="card"><h2>Activity Log</h2><table><tr><th>Resident</th><th>Status</th><th>Time</th><th>Note</th></tr>{log_rows}</table></div>'
    conn.close(); return layout(request, "Check In / Out", body)

@app.post("/checkin_action")
def checkin_action(resident: str = Form(...), action: str = Form(...), note: str = Form("")):
    conn = db(); conn.execute("INSERT INTO checkins(resident, status, time, note) VALUES(?,?,?,?)", (resident, action, datetime.now().strftime("%Y-%m-%d %H:%M"), note)); conn.commit(); conn.close(); return RedirectResponse("/checkin", status_code=303)

@app.get("/drugtests", response_class=HTMLResponse)
def drugtests(request: Request):
    conn = db(); rows = conn.execute("SELECT * FROM drugtests ORDER BY id DESC").fetchall(); log_rows = "".join([f"<tr><td>{r['resident']}</td><td>{status_badge(r['result'])}</td><td>{r['date']}</td><td>{r['notes'] or ''}</td></tr>" for r in rows]) or "<tr><td colspan='4'>No drug tests yet.</td></tr>"
    body = f'<div class="card"><h2>Drug Test Log</h2><form method="post" action="/addtest">{resident_select(conn)}<select name="result" required><option value="">Result</option><option value="Negative">Negative</option><option value="Positive">Positive</option></select><input name="notes" placeholder="Notes"><button>Add</button></form></div><div class="card"><table><tr><th>Resident</th><th>Result</th><th>Date</th><th>Notes</th></tr>{log_rows}</table></div>'
    conn.close(); return layout(request, "Drug Tests", body)

@app.post("/addtest")
def addtest(resident: str = Form(...), result: str = Form(...), notes: str = Form("")):
    conn = db(); conn.execute("INSERT INTO drugtests(resident, result, notes, date) VALUES(?,?,?,?)", (resident, result, notes, datetime.now().strftime("%Y-%m-%d"))); conn.commit(); conn.close(); return RedirectResponse("/drugtests", status_code=303)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run("houseflow_app:app", host="0.0.0.0", port=port)
