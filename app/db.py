import sqlite3, pathlib, datetime
DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "data.sqlite"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    con = get_conn(); cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users(
        user_id INTEGER PRIMARY KEY,
        name TEXT,
        tz TEXT DEFAULT 'Europe/Berlin',
        tone TEXT DEFAULT 'тёплый поддерживающий',
        boundaries TEXT DEFAULT 'избегать медицины/эротики/оскорблений',
        topics TEXT DEFAULT 'самочувствие,учёба/работа,отношения,привычки',
        checkin_hour INTEGER DEFAULT 9,
        quiet_hours TEXT DEFAULT '22-08',
        created_at TEXT
    );""")
    cur.execute("""CREATE TABLE IF NOT EXISTS notes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        ts TEXT,
        mood INTEGER,
        text TEXT
    );""")
    con.commit(); con.close()

def upsert_user(user_id:int, **fields):
    con = get_conn(); cur = con.cursor()
    now = datetime.datetime.utcnow().isoformat()
    cur.execute("INSERT OR IGNORE INTO users(user_id, created_at) VALUES(?, ?)", (user_id, now))
    for k,v in fields.items():
        cur.execute(f"UPDATE users SET {k}=? WHERE user_id=?", (v, user_id))
    con.commit(); con.close()

def get_user(user_id:int):
    con = get_conn(); cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    con.close()
    return dict(row) if row else None

def add_note(user_id:int, text:str, mood:int|None=None):
    con = get_conn(); cur = con.cursor()
    cur.execute("INSERT INTO notes(user_id, ts, mood, text) VALUES(?,?,?,?)",
                (user_id, datetime.datetime.utcnow().isoformat(), mood, text))
    con.commit(); con.close()

def last_notes(user_id:int, limit:int=10):
    con = get_conn(); cur = con.cursor()
    cur.execute("SELECT ts, mood, text FROM notes WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit))
    rows = cur.fetchall(); con.close()
    return [dict(r) for r in rows]
