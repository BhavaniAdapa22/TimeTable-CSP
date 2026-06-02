import sqlite3
import json

DB_PATH = "database.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS faculty (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                entries TEXT NOT NULL DEFAULT '[]',
                common_labs TEXT NOT NULL DEFAULT '[]',
                workload TEXT NOT NULL DEFAULT '{"totalHours":0,"labHours":0,"theoryHours":0}',
                schedule TEXT NOT NULL DEFAULT '{}'
            )
        """)
        conn.commit()

# =========================
# CRUD FUNCTIONS
# =========================

def get_all_faculty():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM faculty").fetchall()
    return [{
        "id": r["id"],
        "name": r["name"],
        "entries": json.loads(r["entries"]),
        "commonLabs": json.loads(r["common_labs"])
    } for r in rows]

def add_faculty(data):
    name = data["name"]
    entries = json.dumps(data.get("entries", []))
    common = json.dumps(data.get("commonLabs", []))

    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO faculty (name, entries, common_labs) VALUES (?, ?, ?)",
            (name, entries, common)
        )
        conn.commit()
        return cur.lastrowid

def update_faculty(fid, data):
    with get_db() as conn:
        conn.execute(
            "UPDATE faculty SET name=?, entries=?, common_labs=? WHERE id=?",
            (data["name"], json.dumps(data.get("entries", [])),
             json.dumps(data.get("commonLabs", [])), fid)
        )
        conn.commit()

def delete_faculty(fid):
    with get_db() as conn:
        conn.execute("DELETE FROM faculty WHERE id=?", (fid,))
        conn.commit()

def update_workload_and_schedule(fid, workload, schedule):
    with get_db() as conn:
        conn.execute(
            "UPDATE faculty SET workload=?, schedule=? WHERE id=?",
            (json.dumps(workload), json.dumps(schedule), fid)
        )
        conn.commit()

def reset_all():
    with get_db() as conn:
        conn.execute(
            "UPDATE faculty SET workload=?, schedule=?",
            (json.dumps({"totalHours":0,"labHours":0,"theoryHours":0}), json.dumps({}))
        )
        conn.commit()