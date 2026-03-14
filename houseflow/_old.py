from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
import sqlite3
from datetime import datetime

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="houseflow-secret")

RENT_AMOUNT = 200

BEDS = [
    "B1","B2","B3",
    "1A","1B","2A","2B",
    "3A","3B","4A","4B",
    "M1"
]

def db():
    conn = sqlite3.connect("houseflow.db")
    conn.row_factory = sqlite3.Row
    return conn

def init():
    conn=db()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY,
        username TEXT,
        password TEXT,
        role TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS residents(
        id INTEGER PRIMARY KEY,
        name TEXT,
        bed TEXT,
        phone TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS rent(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        amount INTEGER,
        status TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS supplies(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        item TEXT,
        status TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS overnights(
        id INTEGER PRIMARY KEY,
        resident TEXT,
        date_out TEXT,
        date_in TEXT,
        status TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS checkins(
        id INTEGER PRIMARY KEY,
        resident TEXT,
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

    conn.commit()

    # create manager if none exists
    user=conn.execute("SELECT * FROM users").fetchone()
    if not user:
        conn.execute(
        "INSERT INTO users(username,password,role) VALUES(?,?,?)",
        ("manager","houseflow123","manager")
        )
        conn.commit()

    conn.close()

@app.on_event("startup")
def startup():
    init()

def layout(title,body):
    return HTMLResponse(f"""
    <html>
    <head>
    <title>{title}</title>
    <style>
    body{{font-family:Arial;background:#0f172a;color:white;padding:40px}}
    input,button,select{{padding:8px;margin:4px}}
    a{{color:cyan}}
    </style>
    </head>
    <body>
    <h1>HouseFlow – New Life Sober Living</h1>
    <a href="/">Dashboard</a> |
    <a href="/residents">Residents</a> |
    <a href="/rent">Rent</a> |
    <a href="/supplies">Supplies</a> |
    <a href="/overnights">Overnights</a> |
    <a href="/checkin">Curfew</a> |
    <a href="/drugtests">Drug Tests</a>
    <hr>
    {body}
    </body>
    </html>
    """)

@app.get("/",response_class=HTMLResponse)
def dashboard():

    conn=db()

    residents=conn.execute("SELECT * FROM residents").fetchall()
    supplies=conn.execute("SELECT * FROM supplies WHERE status='Pending'").fetchall()
    overnights=conn.execute("SELECT * FROM overnights WHERE status='Pending'").fetchall()

    openbeds=len(BEDS)-len(residents)

    body=f"""
    <h2>Dashboard</h2>

    Residents: {len(residents)}<br>
    Open Beds: {openbeds}<br>
    Supply Requests: {len(supplies)}<br>
    Overnight Requests: {len(overnights)}<br>
    """

    conn.close()

    return layout("Dashboard",body)

@app.get("/residents",response_class=HTMLResponse)
def residents():

    conn=db()
    residents=conn.execute("SELECT * FROM residents").fetchall()

    rows="".join([f"<li>{r['name']} — {r['bed']}</li>" for r in residents])

    body=f"""
    <h2>Add Resident</h2>

    <form method=post action=/addresident>
    <input name=name placeholder="Name">
    <select name=bed>
    {''.join([f'<option>{b}</option>' for b in BEDS])}
    </select>
    <button>Add</button>
    </form>

    <h2>Residents</h2>
    <ul>{rows}</ul>
    """

    conn.close()

    return layout("Residents",body)

@app.post("/addresident")
def addresident(name:str=Form(...),bed:str=Form(...)):

    conn=db()

    conn.execute(
    "INSERT INTO residents(name,bed) VALUES(?,?)",
    (name,bed)
    )

    conn.commit()
    conn.close()

    return RedirectResponse("/residents",303)

@app.get("/rent",response_class=HTMLResponse)
def rent():

    conn=db()

    rows=conn.execute("SELECT * FROM rent").fetchall()

    table="".join([f"<li>{r['resident']} — ${r['amount']} — {r['status']}</li>" for r in rows])

    body=f"""
    <h2>Generate Weekly Rent</h2>

    <form method=post action=/genrent>
    <button>Generate $200 Rent</button>
    </form>

    <h2>Ledger</h2>
    <ul>{table}</ul>
    """

    conn.close()

    return layout("Rent",body)

@app.post("/genrent")
def genrent():

    conn=db()

    residents=conn.execute("SELECT * FROM residents").fetchall()

    for r in residents:
        conn.execute(
        "INSERT INTO rent(resident,amount,status) VALUES(?,?,?)",
        (r["name"],RENT_AMOUNT,"Due")
        )

    conn.commit()
    conn.close()

    return RedirectResponse("/rent",303)

@app.get("/supplies",response_class=HTMLResponse)
def supplies():

    conn=db()

    rows=conn.execute("SELECT * FROM supplies").fetchall()

    table="".join([f"<li>{r['resident']} — {r['item']} — {r['status']}</li>" for r in rows])

    body=f"""
    <h2>Request Supply</h2>

    <form method=post action=/addsupply>
    <input name=resident placeholder="Resident">
    <input name=item placeholder="Item">
    <button>Request</button>
    </form>

    <h2>Requests</h2>
    <ul>{table}</ul>
    """

    conn.close()

    return layout("Supplies",body)

@app.post("/addsupply")
def addsupply(resident:str=Form(...),item:str=Form(...)):

    conn=db()

    conn.execute(
    "INSERT INTO supplies(resident,item,status) VALUES(?,?,?)",
    (resident,item,"Pending")
    )

    conn.commit()
    conn.close()

    return RedirectResponse("/supplies",303)

@app.get("/overnights",response_class=HTMLResponse)
def overnights():

    conn=db()

    rows=conn.execute("SELECT * FROM overnights").fetchall()

    table="".join([f"<li>{r['resident']} — {r['date_out']} → {r['date_in']} — {r['status']}</li>" for r in rows])

    body=f"""
    <h2>Request Overnight</h2>

    <form method=post action=/addovernight>
    <input name=resident placeholder="Resident">
    <input name=dateout placeholder="Date Out">
    <input name=datein placeholder="Return Date">
    <button>Request</button>
    </form>

    <h2>Requests</h2>
    <ul>{table}</ul>
    """

    conn.close()

    return layout("Overnights",body)

@app.post("/addovernight")
def addovernight(resident:str=Form(...),dateout:str=Form(...),datein:str=Form(...)):

    conn=db()

    conn.execute(
    "INSERT INTO overnights(resident,date_out,date_in,status) VALUES(?,?,?,?)",
    (resident,dateout,datein,"Pending")
    )

    conn.commit()
    conn.close()

    return RedirectResponse("/overnights",303)

@app.get("/checkin",response_class=HTMLResponse)
def checkin():

    conn=db()

    rows=conn.execute("SELECT * FROM checkins ORDER BY id DESC").fetchall()

    table="".join([f"<li>{r['resident']} — {r['time']} — {r['note']}</li>" for r in rows])

    body=f"""
    <h2>Curfew Check-In</h2>

    <form method=post action=/addcheckin>
    <input name=resident placeholder="Resident">
    <input name=note placeholder="Note">
    <button>Check In</button>
    </form>

    <h2>Log</h2>
    <ul>{table}</ul>
    """

    conn.close()

    return layout("Checkin",body)

@app.post("/addcheckin")
def addcheckin(resident:str=Form(...),note:str=Form("")):

    conn=db()

    conn.execute(
    "INSERT INTO checkins(resident,time,note) VALUES(?,?,?)",
    (resident,datetime.now().strftime("%H:%M"),note)
    )

    conn.commit()
    conn.close()

    return RedirectResponse("/checkin",303)

@app.get("/drugtests",response_class=HTMLResponse)
def drugtests():

    conn=db()

    rows=conn.execute("SELECT * FROM drugtests").fetchall()

    table="".join([f"<li>{r['resident']} — {r['result']} — {r['date']}</li>" for r in rows])

    body=f"""
    <h2>Drug Test Log</h2>

    <form method=post action=/addtest>
    <input name=resident placeholder="Resident">
    <input name=result placeholder="Result">
    <input name=notes placeholder="Notes">
    <button>Add</button>
    </form>

    <ul>{table}</ul>
    """

    conn.close()

    return layout("Drug Tests",body)

@app.post("/addtest")
def addtest(resident:str=Form(...),result:str=Form(...),notes:str=Form("")):

    conn=db()

    conn.execute(
    "INSERT INTO drugtests(resident,result,notes,date) VALUES(?,?,?,?)",
    (resident,result,notes,datetime.now().strftime("%Y-%m-%d"))
    )

    conn.commit()
    conn.close()

    return RedirectResponse("/drugtests",303)