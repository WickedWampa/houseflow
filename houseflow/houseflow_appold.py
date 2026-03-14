
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
import sqlite3
from datetime import datetime

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="houseflow-secret")

RENT_AMOUNT = 200

# Bed layout based on your house
BEDS = [
    "B1","B2","B3",        # Basement
    "1A","1B","2A","2B",   # 1st floor
    "3A","3B","4A","4B",   # 2nd floor
    "M1"                   # Manager room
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
        bed TEXT UNIQUE,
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

    conn.commit()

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
    .card{{background:#1e293b;padding:20px;border-radius:10px;margin-bottom:20px}}
    </style>
    </head>
    <body>

    <h1>HouseFlow – New Life Sober Living</h1>

    <a href="/">Dashboard</a> |
    <a href="/residents">Residents</a> |
    <a href="/rent">Rent</a> |
    <a href="/supplies">Supplies</a> |
    <a href="/overnights">Overnights</a>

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
    rentdue=conn.execute("SELECT * FROM rent WHERE status='Due'").fetchall()

    openbeds=len(BEDS)-len(residents)

    body=f"""
    <div class=card>

    <h2>Dashboard</h2>

    Residents: {len(residents)}<br>
    Open Beds: {openbeds}<br>
    Rent Due: {len(rentdue)}<br>
    Supply Requests: {len(supplies)}<br>
    Overnight Requests: {len(overnights)}<br>

    </div>
    """

    conn.close()

    return layout("Dashboard",body)

@app.get("/residents",response_class=HTMLResponse)
def residents():

    conn=db()

    residents=conn.execute("SELECT * FROM residents").fetchall()

    rows="".join([f"<li>{r['name']} — Bed {r['bed']}</li>" for r in residents])

    bedoptions="".join([f"<option>{b}</option>" for b in BEDS])

    body=f"""
    <div class=card>

    <h2>Add Resident</h2>

    <form method=post action=/addresident>
    <input name=name placeholder="Name">
    <input name=phone placeholder="Phone">
    <select name=bed>
    {bedoptions}
    </select>
    <button>Add</button>
    </form>

    </div>

    <div class=card>

    <h2>Residents</h2>

    <ul>
    {rows}
    </ul>

    </div>
    """

    conn.close()

    return layout("Residents",body)

@app.post("/addresident")
def addresident(name:str=Form(...),bed:str=Form(...),phone:str=Form("")):

    conn=db()

    try:

        conn.execute(
        "INSERT INTO residents(name,bed,phone) VALUES(?,?,?)",
        (name,bed,phone)
        )

        conn.commit()

    except:
        pass

    conn.close()

    return RedirectResponse("/residents",303)

@app.get("/rent",response_class=HTMLResponse)
def rent():

    conn=db()

    rows=conn.execute("SELECT * FROM rent").fetchall()

    table="".join([f"<li>{r['resident']} — ${r['amount']} — {r['status']}</li>" for r in rows])

    body=f"""
    <div class=card>

    <h2>Generate Weekly Rent</h2>

    <form method=post action=/genrent>
    <button>Generate ${RENT_AMOUNT} Rent</button>
    </form>

    </div>

    <div class=card>

    <h2>Ledger</h2>

    <ul>{table}</ul>

    </div>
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
    <div class=card>

    <h2>Request Supply</h2>

    <form method=post action=/addsupply>
    <input name=resident placeholder="Resident">
    <input name=item placeholder="Item">
    <button>Request</button>
    </form>

    </div>

    <div class=card>

    <h2>Requests</h2>

    <ul>{table}</ul>

    </div>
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
    <div class=card>

    <h2>Request Overnight</h2>

    <form method=post action=/addovernight>
    <input name=resident placeholder="Resident">
    <input name=dateout placeholder="Date Out">
    <input name=datein placeholder="Return Date">
    <button>Request</button>
    </form>

    </div>

    <div class=card>

    <h2>Requests</h2>

    <ul>{table}</ul>

    </div>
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
